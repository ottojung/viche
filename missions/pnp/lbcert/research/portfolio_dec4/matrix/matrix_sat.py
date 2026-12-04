"""Constructive SAT synthesis for one-hot 6x6 matrices with <=1 NOT.
Independent replay on all 36 promised inputs. Solver results not Lean receipts.
Exact-size/live-distinct restrictions deliberately used only for construction."""
import json,time,random,sys,itertools
from pathlib import Path
from pysat.solvers import Cadical195
from pysat.card import CardEnc,EncType
N=12;F=(1<<36)-1;T=18489419234
IN=[63<<(6*i) for i in range(6)]+[sum(1<<(i*6+j) for i in range(6)) for j in range(6)]
def replay(gs):
 w=IN[:]
 for op,a,b in gs:
  assert 0<=a<len(w) and 0<=b<len(w)
  w.append(w[a]&w[b] if op=='and' else w[a]|w[b] if op=='or' else w[a]^F)
 return w[-1]
def solve(k,seconds,seed,support=4095):
 st=time.monotonic();nv=0;clauses=[]
 def new():
  nonlocal nv
  nv+=1;return nv
 def card(xs,k,kind):
  nonlocal nv
  e=getattr(CardEnc,kind)(xs,k,top_id=nv,encoding=EncType.seqcounter)
  nv=max(nv,e.nv);clauses.extend(e.clauses)
 gates=[];read=[[] for _ in range(N+k)];nots=[]
 for i in range(k):
  a=[new() for _ in range(N+i)];b=[new() for _ in range(N+i)];o=[new() for _ in range(3)]
  card(a,1,'equals');card(b,1,'equals');card(o,1,'equals');nots.append(o[2]);gates.append((a,b,o))
  for j in range(N+i):
   read[j].extend((a[j],b[j]))
   if j<N and not support>>j&1:clauses.extend([[-a[j]],[-b[j]]])
   clauses.append([-o[2],-a[j],b[j]])
   for l in range(j+1):clauses.append([o[2],-a[j],-b[l]])
 for i in list(range(N,N+k-1))+[i for i in range(N) if support>>i&1]:
  clauses.append(read[i])
 card(nots,1,'equals')
 def row(r):
  w=[bool(v>>r&1) for v in IN]+[new() for _ in range(k)]
  cs=[]
  def add(*ls):
   if not any(l is True for l in ls):cs.append([l for l in ls if l is not False])
  def neg(a):return not a if isinstance(a,bool) else -a
  for i,(a,b,o) in enumerate(gates):
   x,y,z=new(),new(),w[N+i]
   for sel,v in [(a,x),(b,y)]:
    for j,s in enumerate(sel):
     add(-s,-v,w[j]);add(-s,v,neg(w[j]))
   u,v,q=o
   add(-u,-z,x);add(-u,-z,y);add(-u,z,-x,-y)
   add(-v,z,-x);add(-v,z,-y);add(-v,-z,x,y)
   add(-q,-z,-x);add(-q,z,x)
  cs.append([w[-1] if T>>r&1 else -w[-1]])
  return cs,w
 # Every row is encoded, permitting semantic nonduplication constraints.
 roww=[]
 # With only one NOT, every wrong-direction comparable pair must
 # be reversed by that NOT's monotone input. Encode its forced
 # values, not an assumed location of the unary gate.
 used=[v for i,v in enumerate(IN) if support>>i&1]
 on=set();off=set()
 for a in range(36):
  if not T>>a&1:continue
  for b in range(36):
   if T>>b&1:continue
   if all(not(v>>a&1) or (v>>b&1) for v in used):off.add(a);on.add(b)
 print('forced NOT input rows',sorted(on),sorted(off),flush=True)

 for r in range(36):
  cs,w=row(r);clauses.extend(cs);roww.append(w)
  if r in on or r in off:
   v0=r in on
   for i,(_,_,o) in enumerate(gates):
    # NOT output is opposite forced input.
    clauses.append([-o[2],-w[N+i] if v0 else w[N+i]])
 for i in range(N,N+k):
  ws=[r[i] for r in roww];clauses.append(ws);clauses.append([-v for v in ws])
  for j in range(i):
   if j<N:
    clauses.append([w[i] if not w[j] else -w[i] for w in roww])
   else:
    diff=[]
    for w in roww:
     x,y,z=w[i],w[j],new();diff.append(z)
     clauses.extend([[-z,x,y],[-z,-x,-y],[z,-x,y],[z,x,-y]])
    clauses.append(diff)
 # Exact-size constructive search only, with bounded conflict batches.
 rng=random.Random(seed);rng.shuffle(clauses);loops=0
 with Cadical195(bootstrap_with=clauses) as solver:
  while time.monotonic()-st<seconds:
   solver.conf_budget(40000);a=solver.solve_limited();loops+=1
   if a is None:continue
   if not a:return dict(status='restricted_unsat',seconds=time.monotonic()-st,loops=loops,variables=nv,clauses=len(clauses))
   model=set(solver.get_model());gs=[]
   for a,b,o in gates:gs.append((('and','or','not')[next(i for i,v in enumerate(o) if v in model)],next(i for i,v in enumerate(a) if v in model),next(i for i,v in enumerate(b) if v in model)))
   assert replay(gs)==T
   return dict(status='witness',gates=gs,seconds=time.monotonic()-st,loops=loops,variables=nv,clauses=len(clauses))
 return dict(status='budget',seconds=time.monotonic()-st,loops=loops,variables=nv,clauses=len(clauses))
if __name__=='__main__':
 rows=[]
 for k,s in [(13,4090),(14,4090)]:
  r=solve(k,120,k+s,s);print(k,s,r,flush=True)
  rows.append(dict(k=k,support=s,**r));Path('matrix-sat.json').write_text(json.dumps(rows,indent=2)+'\n')
  if r['status']=='witness':break
