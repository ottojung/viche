"""Ordinary resolution proof compression from randomized DRUP traces.
Only independently replayed explicit resolution DAGs count as witnesses.
Proof size includes used axioms, and every derived clause. No weakening."""
import itertools,random,collections,json,time,sys
from pathlib import Path
from pysat.solvers import Glucose3,Glucose4,Cadical195,MapleChrono,MapleCM
def php(p,h):
 assert p==5 and h==2
 return [tuple((2*i+k+1)*(-1 if z>>k&1 else 1) for i in (a,b) for k in range(2)) for a,b in itertools.combinations(range(p),2) for z in range(4)]
class Proof:
 def __init__(self,axioms):
  self.clauses=[];self.hints=[];self.index={}
  for c in axioms:self.add(c,None)
 def add(self,c,h):
  c=frozenset(c)
  if c in self.index:return self.index[c]
  i=len(self.clauses);self.index[c]=i;self.clauses.append(c);self.hints.append(h);return i
 def res(self,a,b,v):
  if v not in self.clauses[a]:a,b=b,a
  assert v in self.clauses[a] and -v in self.clauses[b]
  c=(self.clauses[a]-{v})|(self.clauses[b]-{-v})
  assert not any(-l in c for l in c)
  return self.add(c,(a,b,v))
 def trace(self,target,rng,mode=0):
  target=frozenset(target)
  if any(-l in target for l in target):return None
  # Subsumption first; each retained subset may replace the intended lemma.
  subset=[i for i,c in enumerate(self.clauses) if c<=target]
  if subset:return min(subset,key=lambda i:(len(self.clauses[i]),i))
  assigned={-l:None for l in target};order=[]
  assert len(assigned)==len(target)
  while True:
   units=[];conflict=[]
   for i,c in enumerate(self.clauses):
    if any(l in assigned for l in c):continue
    free=[l for l in c if -l not in assigned]
    if not free:conflict.append(i)
    elif len(free)==1:units.append((free[0],i))
   if conflict:break
   if not units:return None
   if mode==0:l,i=rng.choice(units)
   elif mode==1:l,i=min(units,key=lambda q:(len(self.clauses[q[1]]),rng.random()))
   elif mode==2:l,i=min(units,key=lambda q:(sum(assigned.get(-a) is not None for a in self.clauses[q[1]] if -a in assigned),rng.random()))
   else:l,i=min(units,key=lambda q:(-q[1],rng.random()))
   assigned[l]=i;order.append(l)
  # Choose a conflict by size of its transitive implication explanation.
  def estimate(i):
   deps=set();stack=list(self.clauses[i])
   while stack:
    l=-stack.pop();j=assigned[l]
    if j is None or j in deps:continue
    deps.add(j);stack.extend(x for x in self.clauses[j] if x!=l)
   return len(deps)
  a=min(conflict,key=lambda i:(estimate(i),rng.random()))
  for l in reversed(order):
   if -l in self.clauses[a]:a=self.res(assigned[l],a,l)
  assert self.clauses[a]<=target
  return a
 def prune(self,last):
  seen=set();todo=[last]
  while todo:
   i=todo.pop()
   if i in seen:continue
   seen.add(i)
   if self.hints[i]:todo.extend(self.hints[i][:2])
  ix={i:k for k,i in enumerate(sorted(seen))}
  result=[]
  for i in sorted(seen):
   h=self.hints[i]
   result.append((sorted(self.clauses[i]),None if h is None else (ix[h[0]],ix[h[1]],h[2])))
  return result
def audit(proof,p,h):
 ax=set(map(frozenset,php(p,h)));c=[]
 for ls,why in proof:
  z=frozenset(ls)
  if why is None:assert z in ax
  else:
   a,b,v=why;assert a<len(c) and b<len(c) and v in c[a] and -v in c[b]
   assert z==(c[a]-{v})|(c[b]-{-v})
  c.append(z)
 assert c and not c[-1]
 return len(c)
def drup(p,h,rng,solver,mode):
 ax=php(p,h);vs=list(range(1,p*h+1));perm=vs[:];rng.shuffle(perm)
 f=dict(zip(vs,perm));inv={v:k for k,v in f.items()}
 # arbitrary variable sign flips preserve exact proof semantics
 sg={i:rng.choice((-1,1)) for i in vs}
 def mp(l):return (1 if l>0 else -1)*sg[abs(l)]*f[abs(l)]
 def un(l):return (1 if l>0 else -1)*sg[inv[abs(l)]]*inv[abs(l)]
 c=[[mp(l) for l in ls] for ls in ax]
 rng.shuffle(c)
 for ls in c:rng.shuffle(ls)
 with solver(bootstrap_with=c,with_proof=True) as s:
  assert s.solve() is False
  trace=s.get_proof()
 if trace is None:return None
 pr=Proof(ax)
 for line in trace:
  a=line.split()
  if not a or a[0]=='d':continue
  ls=[un(int(l)) for l in a if int(l)]
  i=pr.trace(ls,rng,mode)
  if i is None:
   if any(-l in ls for l in ls):continue
   raise ValueError(('unverified DRUP addition',ls))
  if not pr.clauses[i]:return pr.prune(i)
 i=pr.trace([],rng,mode)
 return None if i is None else pr.prune(i)
def main():
 p,h,secs=int(sys.argv[1]),int(sys.argv[2]),float(sys.argv[3])
 rng=random.Random(20261202+p);start=time.monotonic()
 solvers=[Glucose3,Glucose4,Cadical195,MapleChrono,MapleCM]
 best=100000;hist=collections.Counter();i=0
 while time.monotonic()-start<secs:
  i+=1;solver=solvers[i%len(solvers)]
  try:w=drup(p,h,rng,solver,i%4)
  except NotImplementedError:continue
  if w is None:continue
  n=audit(w,p,h);hist[n]+=1
  if n<best:
   best=n;Path(f'php-{p}-{h}-best.json').write_text(json.dumps(dict(p=p,h=h,proof=w,length=n,solver=solver.__name__,trial=i),indent=2)+'\n')
   print('improvement',i,best,solver.__name__,round(time.monotonic()-start,2),flush=True)
  if i%100==0:print('progress',i,'best',best,'seconds',round(time.monotonic()-start),flush=True)
  if best<=127:break
 print('FINAL',i,best,'distribution',sorted(hist.items()),flush=True)
if __name__=='__main__':main()
