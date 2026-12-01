"""Joint multi-output cuts with arbitrary Boolean relation on the boundary.

A cut can contain dependent gates. The fixed complement must not be
discarded; all candidate divisors are fixed wires independent of every
cut output. The checker is computational replay, not Lean.
"""
import argparse,collections,itertools,json,random,time,threading
from pathlib import Path
from pysat.formula import IDPool
from pysat.card import CardEnc,EncType
from pysat.solvers import Solver
import cover_parity as cp
import joint_rewrite as rw
N=rw.N;FULL=cp.FULL

def forced(g,forces):
 v=list(cp.INP)
 for i,(op,a,b) in enumerate(g,N):
  v.append(forces[i] if i in forces else rw.action(op,v[a],v[b]))
 return v

def retained(g,outs,cuts):
 seen=0;todo=list(outs)
 while todo:
  i=todo.pop()
  if i<N or i in cuts or seen>>(i-N)&1:continue
  seen|=1<<(i-N);op,a,b=g[i-N];todo.append(a)
  if op!=2:todo.append(b)
 return seen

def allowed(g,outs,cuts,care):
 v=rw.evals(g);out=[]
 for j in range(1<<len(cuts)):
  w=forced(g,{i:FULL if j>>k&1 else 0 for k,i in enumerate(cuts)})
  err=(w[outs[0]]^v[outs[0]])|((w[outs[1]]^v[outs[1]]|w[outs[2]]^v[outs[2]])&care)
  out.append(FULL^err)
 assert __import__('functools').reduce(int.__or__,out)==FULL
 return out

def solve(pool,relation,k,seconds,seed):
 rng=random.Random(seed);q=(len(relation)-1).bit_length();m=len(pool)
 assert 1<<q==len(relation)
 v=IDPool();cs=[];sels=[];ops=[];end=time.monotonic()+seconds
 def one(xs):cs.extend(CardEnc.equals(xs,1,vpool=v,encoding=EncType.seqcounter).clauses)
 for j in range(k):
  # Selected pair of earlier wires, same wire is unary NOT.
  pairs={ab:v.id() for ab in itertools.combinations_with_replacement(range(m+j),2)}
  sels.append(pairs);one(list(pairs.values()));o=v.id();ops.append(o)
  for (a,b),z in pairs.items():
   if a==b:cs.append([-z,-o])
 outputs=[[v.id() for _ in range(m+k)] for i in range(q)]
 for o in outputs:one(o)
 seen=set();iterations=0
 with Solver(name='glucose4',bootstrap_with=cs) as s:
  def addrow(r):
   if r in seen:return
   seen.add(r);values=[]
   for j,sel in enumerate(sels):
    av,bv,y,un=v.id(),v.id(),v.id(),v.id()
    for (a,b),z in sel.items():
     s.add_clause([-z,un if a==b else -un])
     for i,u in ((a,av),(b,bv)):
      if i<m:s.add_clause([-z,u if pool[i]>>r&1 else -u])
      else:
       w=values[i-m];s.add_clause([-z,-u,w]);s.add_clause([-z,u,-w])
    values.append(y);o=ops[j]
    for cl in ((-o,-av,y),(-o,-bv,y),(-o,av,bv,-y),(o,av,-y),(o,bv,-y),(o,-av,-bv,y)):s.add_clause([un,*cl])
    s.add_clause([-un,-av,-y]);s.add_clause([-un,av,y])
   ys=[]
   for choices in outputs:
    y=v.id();ys.append(y)
    for i,z in enumerate(choices):
     if i<m:s.add_clause([-z,y if pool[i]>>r&1 else -y])
     else:
      w=values[i-m];s.add_clause([-z,-y,w]);s.add_clause([-z,y,-w])
   for j,a in enumerate(relation):
    if not a>>r&1:s.add_clause([-y if j>>i&1 else y for i,y in enumerate(ys)])
  groups=collections.defaultdict(list)
  for r in range(256):
   mask=sum((a>>r&1)<<i for i,a in enumerate(relation))
   if mask!=((1<<len(relation))-1):groups[mask].append(r)
  for rows in groups.values():
   for r in rng.sample(rows,min(2,len(rows))):addrow(r)
  while time.monotonic()<end:
   iterations+=1;timer=threading.Timer(max(.001,end-time.monotonic()),s.interrupt);timer.start()
   try:ans=s.solve_limited(expect_interrupt=True)
   finally:timer.cancel();s.clear_interrupt()
   if ans is not True:return None,dict(status='unsat' if ans is False else 'unknown',rows=len(seen),iterations=iterations)
   model={x for x in s.get_model() if x>0};vals=list(pool);g=[]
   for j,sel in enumerate(sels):
    a,b=next(ab for ab,z in sel.items() if z in model);op=2 if a==b else int(ops[j] in model)
    g.append((op,a,b));vals.append(rw.action(op,vals[a],vals[b]))
   oi=[next(i for i,z in enumerate(o) if z in model) for o in outputs]
   err=0
   for j,mask in enumerate(relation):
    region=FULL
    for i,o in enumerate(oi):region&=vals[o] if j>>i&1 else FULL^vals[o]
    err|=region&~mask
   if not err:return (g,oi),dict(status='found',rows=len(seen),iterations=iterations)
   bad=list(cp.bits(err));assert not any(x in seen for x in bad)
   for r in rng.sample(bad,min(10,len(bad))):addrow(r)
 return None,dict(status='unknown',rows=len(seen),iterations=iterations)

def rebuild(g,outs,exprs):
 out=[];vals=list(cp.INP);known={x:i for i,x in enumerate(vals)};memo={i:i for i in range(N)}
 def add(op,a,b):
  z=rw.action(op,vals[a],vals[b])
  if z not in known:
   known[z]=len(vals);vals.append(z);out.append((op,a,b))
  return known[z]
 def ex(e):
  if isinstance(e,int):return visit(e)
  op,a,b=e;a=ex(a);b=a if op==2 else ex(b);return add(op,a,b)
 def visit(i):
  if i not in memo:
   if i in exprs:memo[i]=ex(exprs[i])
   else:
    op,a,b=g[i-N];memo[i]=add(op,visit(a),visit(a if op==2 else b))
  return memo[i]
 o=tuple(visit(i) for i in outs)
 return rw.rebuild(out,o)

def attempt(g,outs,care,cuts,seconds,seed,cap=5):
 f=retained(g,outs,cuts);removed=len(g)-f.bit_count()
 if removed<2 or removed>cap+1:return None,dict(status='size',removed=removed)
 c=rw.cones(g);v=rw.evals(g);mask=sum(1<<(i-N) for i in cuts)
 div={v[i]:i for i in reversed(range(len(v))) if not(c[i]&mask) and (i<N or f>>(i-N)&1)}
 relation=allowed(g,outs,cuts,care)
 w,info=solve(list(div),relation,removed-1,seconds,seed)
 info.update(removed=removed,divisors=len(div),cuts=list(cuts),k=removed-1)
 if not w:return None,info
 es=list(div.values())
 for op,a,b in w[0]:es.append((op,es[a],es[b]))
 h,o=rebuild(g,outs,{i:es[j] for i,j in zip(cuts,w[1])})
 if len(h)>=len(g):return None,dict(info,status='not-improved')
 return (h,o),info

def run(d,seconds,out,seed):
 rng=random.Random(seed);mask=d['mask'];marks=d['marks'];w=d['best'];g,outs=rw.rebuild(w['gates'],(w['output'],w['p'],w['q']));care=cp.truth(mask)
 assert cp.replay(mask,marks,g,*outs)
 end=time.monotonic()+seconds;attempts=[]
 def save():
  out.write_text(json.dumps(dict(mask=mask,marks=marks,budget=d['budget'],best=dict(cost=len(g),gates=g,output=outs[0],p=outs[1],q=outs[2]),attempts=attempts),indent=2)+'\n')
 save()
 while time.monotonic()<end and len(g)>d['budget']:
  choices=[]
  for q in (2,3):
   for cuts in itertools.combinations(range(N,N+len(g)),q):
    f=retained(g,outs,cuts);removed=len(g)-f.bit_count()
    if 2<=removed<=6:
     # prioritize cross-output shared improvements; modest local sizes first
     choices.append((abs(removed-4),-q,rng.random(),cuts))
  choices.sort();changed=False
  for _,_,_,cuts in choices:
   left=end-time.monotonic()
   if left<=0:break
   w,info=attempt(g,outs,care,cuts,min(1.7,left),rng.randrange(1<<30))
   attempts.append(info)
   if w:
    g,outs=w;assert cp.replay(mask,marks,g,*outs);changed=True;print('best',len(g),info,flush=True);save();break
   if len(attempts)%30==0:print('progress',len(attempts),info,flush=True);save()
  if not changed:break
 save();print('final',len(g),len(attempts),collections.Counter(x['status'] for x in attempts),flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('out',type=Path);p.add_argument('--seconds',type=float,default=300);p.add_argument('--seed',type=int,default=128);a=p.parse_args();run(json.loads(a.input.read_text()),a.seconds,a.out,a.seed)
