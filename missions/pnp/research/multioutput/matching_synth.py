"""Perfect-matching synthesis on exact extrema or full-row CEGIS.
Bounded constructive search only; no proof, desk, or publication access.
"""
import argparse,collections,itertools,json,random,time,threading
from pathlib import Path
from pysat.formula import IDPool
from pysat.card import CardEnc,EncType
from pysat.solvers import Solver

TERMS={9:[273,161,266,98,140,84],15:[16897,9217,6145,16450,8322,4354,16420,2180,1284,8232,2120,776,4144,1104,656]}

def specification(n):
 t=TERMS[n]
 return [int(any(x&m==m for m in t)) for x in range(1<<n)]

def boundary(n,truth):
 return [x for x,b in enumerate(truth) if
  (b and all(not truth[x^(1<<i)] for i in range(n) if x>>i&1)) or
  (not b and all(truth[x|1<<i] for i in range(n) if not x>>i&1))]

def bitmask(n,truth):
 return sum(b<<i for i,b in enumerate(truth))

def wire_masks(n):
 # periodic patterns, without per-bit big integer shifts for width 15
 full=(1<<(1<<n))-1
 return [full//((1<<(1<<i))+1)<<(1<<i) for i in range(n)]

def evaluate(n,g):
 full=(1<<(1<<n))-1;v=wire_masks(n)
 for op,a,b in g:
  assert 0<=a<len(v) and 0<=b<len(v)
  v.append(v[a]&v[b] if op==0 else v[a]|v[b] if op==1 else full^v[a])
 return v[-1]

def solve(n,k,seconds,mono,seed,first=True):
 rng=random.Random(seed);truth=specification(n);full=(1<<(1<<n))-1
 target=bitmask(n,truth);rows=boundary(n,truth)
 # First input pairs have two orbits: adjacent edges or disjoint edges.
 # K3,3 row-major 0-1 share a vertex, 0-4 disjoint;
 # K6 lexicographic 0=(0,1),1=(0,2),9=(2,3).
 rep=4 if n==9 else 9
 p=IDPool();cs=[];sels=[];ops=[]
 def one(xs):cs.extend(CardEnc.equals(xs,1,vpool=p,encoding=EncType.seqcounter).clauses)
 for j in range(k):
  m=n+j;a=[p.id() for _ in range(m)];b=[p.id() for _ in range(m)];o=[p.id() for _ in range(2 if mono else 3)]
  one(a);one(b);one(o);sels.append((a,b));ops.append(o)
  pref=[p.id() for _ in range(m)]
  for i,(x,z) in enumerate(zip(b,pref)):
   cs.append([-x,z])
   if i:cs.extend([[-pref[i-1],z],[-z,pref[i-1],x]])
   else:cs.append([-z,x])
  for i,x in enumerate(a):
   for oo in o[:2]:cs.append([-oo,-x,-pref[i]])
  if not mono:
   for x,y in zip(a,b):cs.extend([[-o[2],-x,y],[-o[2],x,-y]])
 if first:
  cs.append([sels[0][0][0]])
  cs.append([sels[0][1][1],sels[0][1][rep]]+([] if mono else [sels[0][1][0]]))
 # all gates used; minimal witness search only, no general UNSAT claim.
 for i in range(n+k-1):
  cs.append([sel[i] for j,ss in enumerate(sels) if n+j>i for sel in ss])
 end=time.monotonic()+seconds;seen=set();iterations=0
 with Solver(name='glucose4',bootstrap_with=cs) as s:
  def addrow(x):
   if x in seen:return
   seen.add(x);vs=[]
   for j,(a,b) in enumerate(sels):
    A,B,y=p.id(),p.id(),p.id();o=ops[j]
    for sel,u in ((a,A),(b,B)):
     for i,z in enumerate(sel):
      if i<n:s.add_clause([-z,u if x>>i&1 else -u])
      else:
       w=vs[i-n];s.add_clause([-z,-u,w]);s.add_clause([-z,u,-w])
    vs.append(y)
    for cl in ((-o[0],-y,A),(-o[0],-y,B),(-o[0],y,-A,-B),(-o[1],y,-A),(-o[1],y,-B),(-o[1],-y,A,B)):s.add_clause(cl)
    if not mono:s.add_clause([-o[2],-y,-A]);s.add_clause([-o[2],y,A])
   s.add_clause([vs[-1] if truth[x] else -vs[-1]])
  if mono or n==9:
   for x in rows:addrow(x)
  else:
   for b in (0,1):
    r=[x for x in rows if truth[x]==b]
    for x in rng.sample(r,min(16,len(r))):addrow(x)
  while time.monotonic()<end:
   iterations+=1;timer=threading.Timer(max(.001,end-time.monotonic()),s.interrupt);timer.start()
   try:ans=s.solve_limited(expect_interrupt=True)
   finally:timer.cancel();s.clear_interrupt()
   if ans is not True:return None,dict(status='unsat' if ans is False else 'unknown',rows=len(seen),iterations=iterations,variables=p.top,clauses=s.nof_clauses())
   model={x for x in s.get_model() if x>0};g=[]
   for j,(a,b) in enumerate(sels):
    u=next(i for i,z in enumerate(a) if z in model);v=next(i for i,z in enumerate(b) if z in model);o=next(i for i,z in enumerate(ops[j]) if z in model)
    g.append((o,u,v))
   err=evaluate(n,g)^target
   if not err:return g,dict(status='found',rows=len(seen),iterations=iterations)
   assert not mono and not any(err>>x&1 for x in seen)
   bad=[]
   while err:
    b=err&-err;bad.append(b.bit_length()-1);err^=b
   for x in rng.sample(bad,min(12,len(bad))):addrow(x)
   if iterations%5==0:print('CEGIS',iterations,'rows',len(seen),flush=True)
 return None,dict(status='unknown',rows=len(seen),iterations=iterations)

def baseline(n,seed=41):
 # A direct factored monotone DNF, allowing repeated common subexpressions.
 import sys
 from missions.pnp.lbcert.research.graph_property_factor.search import Builder,dual
 rng=random.Random(seed);t=TERMS[n];cs=dual(n,t);best=None
 for _ in range(3000):
  for op,ts in ((0,t),(1,cs)):
   b=Builder(n,op,rng,rng.choice((0,.5,2)))
   o=b.formula(ts)
   if o!=n+len(b.g)-1:continue
   if best is None or len(b.g)<len(best):
    assert evaluate(n,b.g)==bitmask(n,specification(n))
    best=b.g
 return best

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('n',type=int,choices=(9,15));p.add_argument('k',type=int);p.add_argument('out',type=Path);p.add_argument('--seconds',type=float,default=240);p.add_argument('--mono',action='store_true');p.add_argument('--seed',type=int,default=41);p.add_argument('--baseline',action='store_true');a=p.parse_args()
 print('width',a.n,'budget',a.k,'boundary',len(boundary(a.n,specification(a.n))),flush=True)
 st=time.monotonic()
 if a.baseline:
  w=baseline(a.n,a.seed);info=dict(status='baseline',cost=len(w))
 else:w,info=solve(a.n,a.k,a.seconds,a.mono,a.seed)
 a.out.write_text(json.dumps(dict(n=a.n,k=a.k,mono=a.mono,gates=w,seconds=time.monotonic()-st,**info),indent=2)+'\n');print(info,flush=True)
