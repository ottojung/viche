"""Global shared conjunction + biclique cover + required parity-pair masks.
UNSAT applies only to this circuit family. Replay full three-output care.
"""
import argparse,collections,itertools,json,time,threading
from pathlib import Path
from pysat.formula import IDPool
from pysat.card import CardEnc,EncType
from pysat.solvers import Solver
import cover_parity as cp

def solve(mask,marks,k,seconds,force=True):
 es=cp.graph(mask);rs=cp.rectangles(mask);a,b,c=marks
 pairs=[(1<<a)|(1<<b),(1<<b)|(1<<c)]
 if not all(tuple(sorted(e)) in es for e in [(a,b),(b,c)]):
  return None,dict(status='unsupported',reason='nonedge parity')
 # Candidate conjunctions are all subsets of biclique banks or parity masks.
 sets=set()
 for z in [x for a,b,e in rs for x in (a,b)]+pairs:
  s=z
  while s:
   if s.bit_count()>1:sets.add(s)
   s=(s-1)&z
 pool=IDPool();sv={s:pool.id() for s in sorted(sets)};rv=[pool.id() for r in rs];cs=[];prod={}
 for i,(a,b,e) in enumerate(rs):
  for s in (a,b):
   if s in sv:cs.append([-rv[i],sv[s]])
 for i in range(len(es)):cs.append([z for z,(_,_,e) in zip(rv,rs) if e>>i&1])
 for s,z in sv.items():
  opts=[]
  # Disjoint and overlapping strict smaller producer masks.
  sub=[u for u in range(1,s) if u&s==u]
  for a,b in itertools.combinations(sub,2):
   if a|b!=s:continue
   w=pool.id();opts.append((w,a,b));cs.append([-w,z])
   for u in (a,b):
    if u in sv:cs.append([-w,sv[u]])
  cs.append([-z,*[w for w,_,_ in opts]])
  if len(opts)>1:cs.extend(CardEnc.atmost([w for w,_,_ in opts],1,vpool=pool,encoding=EncType.seqcounter).clauses)
  prod[s]=opts
 for s in pairs:cs.append([sv[s]])
 # k = unique conjunctions + r ORs + r-1 ANDs + 2 NOTs
 pay=list(sv.values())+rv
 for z in rv:
  w=pool.id();cs.extend([[-z,w],[-w,z]]);pay.append(w)
 cs.extend(CardEnc.atmost(pay,k-1,vpool=pool,encoding=EncType.seqcounter).clauses)
 info=dict(mask=mask,marks=marks,budget=k,sets=len(sv),rectangles=len(rs),variables=pool.top,clauses=len(cs))
 with Solver(name='glucose4',bootstrap_with=cs) as solver:
  st=time.monotonic();timer=threading.Timer(seconds,solver.interrupt);timer.start()
  try:ans=solver.solve_limited(expect_interrupt=True)
  finally:timer.cancel();solver.clear_interrupt()
  info['seconds']=time.monotonic()-st
  if ans is not True:return None,dict(info,status='unsat' if ans is False else 'unknown')
  val={x for x in solver.get_model() if x>0}
 g=[];wires={1<<i:i for i in range(8)}
 def add(op,a,b):
  g.append((op,a,b));return 9+len(g)
 def emit(s):
  if s not in wires:
   w,a,b=next(x for x in prod[s] if x[0] in val)
   wires[s]=add(0,emit(a),emit(b))
  return wires[s]
 selected=[(a,b) for z,(a,b,e) in zip(rv,rs) if z in val]
 terms=[add(1,emit(a),emit(b)) for a,b in selected];out=terms[0]
 for t in terms[1:]:out=add(0,out,t)
 p,q=[add(2,j,j) for j in [emit(s) for s in pairs]]
 assert len(g)<=k and cp.replay(mask,marks,g,out,p,q)
 return dict(gates=g,output=out,p=p,q=q,cost=len(g),rectangles=selected),dict(info,status='found')

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mask',type=int);p.add_argument('marks',nargs=3,type=int);p.add_argument('budget',type=int);p.add_argument('out',type=Path);p.add_argument('--seconds',type=float,default=180);a=p.parse_args()
 sol,info=solve(a.mask,a.marks,a.budget,a.seconds)
 a.out.write_text(json.dumps(dict(witness=sol,**info),indent=2)+'\n');print(info,sol,flush=True)
