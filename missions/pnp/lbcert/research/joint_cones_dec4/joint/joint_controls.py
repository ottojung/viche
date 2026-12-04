"""Independent brute force forward bank enumeration and SAT controls."""
import joint_sat as A,joint_cones as B
from pysat.solvers import Cadical195
from itertools import combinations
from random import Random
from pathlib import Path
import json,time
def bests(n,m,K):
 A.configure(n,m);B.configure(n,m);F=A.F
 b={};front={tuple(sorted(A.IN))}
 for k in range(K+1):
  print('forward',n,m,k,len(front),flush=True)
  for a in front:
   s=set(a)
   for x in a:
    if F^x in s:b.setdefault(x,k)
  if k==K:break
  nxt=set()
  for a in front:
   s=set(a)
   for x,y in combinations(a,2):
    for z in (x&y,x|y):
     if z not in s and 0<z<F:nxt.add(tuple(sorted((*a,z))))
  front=nxt
 return b
out=[]
for n,m,K in [(2,2,4),(2,3,4),(3,3,3)]:
 b=bests(n,m,K);F=A.F
 targets=[t for t in range(1,F) if t not in A.IN and F^t not in A.IN and t<F^t]
 if n*m==9:targets=[t for t in targets if t in b or t%11==0]
 for t in targets:
  for k in range(2,K+1):
   want=b.get(t,99)<=k
   for mod in (A,B):
    cs,nv,g,a=mod.encode(t,k)
    with Cadical195(bootstrap_with=cs) as s:
     got=s.solve()
     assert got==want,(n,m,t,k,mod.__name__,got,want)
     if got:
      w,o=mod.decode(set(s.get_model()),g,a,t)
      assert len(w)<=k
    out.append(dict(n=n,m=m,table=t,k=k,variant=mod.__name__,sat=got))
 print('controls',n,m,'cumulative',len(out),flush=True)
 Path('joint-controls.json').write_text(json.dumps(out,indent=2)+'\n')
print('PASS',len(out),'SAT',sum(r['sat'] for r in out),flush=True)
