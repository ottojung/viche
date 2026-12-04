"""Independent forward enumeration versus union of phase encodings."""
import itertools,json,time
from pathlib import Path
from pysat.solvers import Cadical195
from phase_sat import enc,decode
def forward(n,m,K):
 F=(1<<(n*m))-1;IN=[((1<<m)-1)<<(m*i) for i in range(n)]+[sum(1<<(m*i+j) for i in range(n)) for j in range(m)]
 front={tuple(sorted(IN))};best={}
 for k in range(K+1):
  for a in front:
   s=set(a)
   for v in a:
    if F^v in s:best.setdefault(v,k)
  if k==K:break
  nxt=set()
  for a in front:
   s=set(a)
   for x,y in itertools.combinations(a,2):
    for v in (x&y,x|y):
     if v not in s and 0<v<F:nxt.add(tuple(sorted((*a,v))))
  front=nxt
 return IN,best
out=[]
for n,m,K in [(2,2,4),(2,3,4),(3,3,3)]:
 IN,best=forward(n,m,K);F=(1<<(n*m))-1
 for t in range(1,F):
  if t>=F^t or t in IN or F^t in IN or (n*m==9 and t%11 and t not in best):continue
  for k in range(2,K+1):
   got=False
   for a in range(1,k):
    for b in range(1,k-a+1):
     cs,nv,g,active,ins,o=enc(n,m,t,k,a,b)
     with Cadical195(bootstrap_with=cs) as s:
      if s.solve():
       w,os=decode(set(s.get_model()),g,active,ins,o,t,F)
       assert len(w)<=k;got=True;break
    if got:break
   assert got==(best.get(t,99)<=k),(n,m,t,k,got,best.get(t))
   out.append(dict(n=n,m=m,t=t,k=k,found=got))
 print(n,m,len(out),'matched',flush=True)
 Path('phase-controls.json').write_text(json.dumps(out,indent=2)+'\n')
print('PASS',len(out),'SAT',sum(r['found'] for r in out),flush=True)
