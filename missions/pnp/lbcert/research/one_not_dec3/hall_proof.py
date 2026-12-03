"""Construct and optimize explicit ordinary resolution DAGs for PHP.
No weakening. The cost of every used axiom is included."""
from resolution import Proof,php,audit
import itertools,random,collections,time,json,sys,re
from pathlib import Path
def hall(p,h,rng):
 pr=Proof(php(p,h))
 # Select one predecessor pigeon per Hall rectangle; all subsets
 # share the actual clause identities.
 chosen={}
 def prove(S,T):
  S,T=tuple(sorted(S)),tuple(sorted(T))
  target=frozenset(i*h+j+1 for i in S for j in T)
  if target in pr.index:return pr.index[target]
  i=chosen.setdefault((S,T),rng.choice(S))
  U=tuple(q for q in S if q!=i)
  out=pr.index[frozenset(i*h+j+1 for j in range(h))]
  H=list(set(range(h))-set(T));rng.shuffle(H)
  for j in H:
   a=prove(U,T+(j,))
   Q=list(U);rng.shuffle(Q)
   for q in Q:
    neg=pr.index[frozenset((-(i*h+j+1),-(q*h+j+1)))]
    a=pr.res(a,neg,q*h+j+1)
   out=pr.res(out,a,i*h+j+1)
  assert pr.clauses[out]==target
  return out
 return pr.prune(prove(tuple(range(p)),()))
def load_lean(path,p,h):
 s=Path(path).read_text()
 items=re.findall(r'\((\{[^}]*\}|∅),\s*(none|some \((\d+), (\d+), \((\d+), (\d+)\)\))\)',s)
 out=[]
 for i,(ls,_,a,b,x,y) in enumerate(items):
  c=[(int(a)*h+int(b)+1)*(1 if t=='true' else -1) for a,b,t in re.findall(r'\(\((\d+), (\d+)\), (true|false)\)',ls)]
  out.append((sorted(c),None if not a else (len(items)-i-2-int(a),len(items)-i-2-int(b),int(x)*h+int(y)+1)))
 out.reverse();assert audit(out,p,h)==len(items)
 return out
def ancestors(w):
 a=[]
 for i,(_,h) in enumerate(w):a.append((1<<i)|(a[h[0]]|a[h[1]] if h else 0))
 return a
def rebuild(w,alts,p,h):
 pr=Proof(php(p,h));ix={}
 for i,(c,why) in enumerate(w):
  if why is None:ix[i]=pr.index[frozenset(c)];continue
  a,b,v=alts.get(i,why)
  a,b=ix[a],ix[b]
  # If a parent was strengthened and the pivot vanished, the resolvent
  # is subsumed by that parent. Preserve strengthened descendants.
  A,B=pr.clauses[a],pr.clauses[b]
  if v not in A:ix[i]=a
  elif -v not in B:ix[i]=b
  else:ix[i]=pr.res(a,b,v)
  assert pr.clauses[ix[i]]<=frozenset(c)
 return pr.prune(ix[len(w)-1])
def optimize(w,p,h,rng,seconds):
 start=time.monotonic();best=w;cur=w;trials=0;hits=0
 while time.monotonic()-start<seconds:
  trials+=1;cl=[frozenset(c) for c,_ in cur];anc=ancestors(cur);options=[]
  order=list(range(len(cur)));rng.shuffle(order)
  # Find cheaper alternative parents for a clause (or any stronger
  # resolvent), from the current proof's predecessors.
  for i in order[:min(20,len(order))]:
   if cur[i][1] is None:continue
   T=cl[i];rest=anc[-1]&~anc[i]
   cands=[]
   for a in range(i):
    A=cl[a];d=A-T
    if len(d)>1:continue
    for v in (d if d else A):
     if v<=0:continue
     for b in range(i):
      B=cl[b]
      if -v in B and (B-{-v})<=T and (A-{v})<=T:
       if (a,b,v)!=cur[i][1]:
        cost=(rest|anc[a]|anc[b]|(1<<i)).bit_count()
        cands.append((cost,a,b,v))
   if cands:
    cands.sort()
    for _,a,b,v in cands[:4]:
     q=rebuild(cur,{i:(a,b,v)},p,h)
     if q!=cur:options.append(q)
   if len(options)>12:break
  if not options:
   cur=best if rng.random()<.8 else hall(p,h,rng);continue
  options.sort(key=len)
  q=rng.choice(options[:min(4,len(options))])
  if len(q)<=len(cur)+int(rng.random()<.1):cur=q;hits+=1
  elif rng.random()<.2:cur=best
  if len(cur)<len(best):
   best=cur;audit(best,p,h)
   print('improved',len(best),trials,round(time.monotonic()-start,1),flush=True)
   Path(f'hall-{p}-{h}-best.json').write_text(json.dumps(dict(p=p,h=h,length=len(best),proof=best),indent=2)+'\n')
  if trials%200==0:print('progress',trials,len(best),len(cur),hits,flush=True)
  if len(best)<=119 and p==5:break
 return best,trials,hits
def main():
 p,h,secs=int(sys.argv[1]),int(sys.argv[2]),float(sys.argv[3]);rng=random.Random(20261202)
 root=(Path(__file__).resolve().parents[2]/'generators'/'phpcert')
 old=load_lean(root/f'cert_{p}_{h}.lean',p,h)
 best=old;hist=collections.Counter()
 for _ in range(500):
  w=hall(p,h,rng);audit(w,p,h);hist[len(w)]+=1
  if len(w)<len(best):best=w
 print('old',len(old),'Hall',dict(hist),'best',len(best),flush=True)
 Path(f'hall-{p}-{h}-best.json').write_text(json.dumps(dict(p=p,h=h,length=len(best),proof=best),indent=2)+'\n')
 w,n,hits=optimize(best,p,h,rng,secs);print('FINAL',len(w),n,hits,flush=True)
if __name__=='__main__':main()
