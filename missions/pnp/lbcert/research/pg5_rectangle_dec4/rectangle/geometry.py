"""Exact PG(2,5) coordinates and largest-rectangle orbit representatives.
Anchor using a noncollinear triple; no claim of a lower bound."""
from itertools import product,combinations
from pathlib import Path
from collections import deque,Counter
import json,re,time
P=5;N=31;F=(1<<N)-1
def norm(x):
 z=next(i for i in x if i);v=pow(z,-1,P);return tuple(i*v%P for i in x)
V=sorted({norm(x) for x in product(range(P),repeat=3) if any(x)})
I={x:i for i,x in enumerate(V)}
def dot(a,b):return sum(x*y for x,y in zip(a,b))%5
def mask(a):return sum(1<<i for i,x in enumerate(V) if not dot(a,x))
std=[mask(a) for a in V]
rows=json.loads(Path('matrix-rows.json').read_text())
assert len(rows)==31 and all(x.bit_count()==6 for x in rows)
assert all((a&b).bit_count()==1 for a,b in combinations(rows,2))
def mul(m,x):return tuple(dot(a,x) for a in m)
def perm(m):return tuple(I[norm(mul(m,x))] for x in V)
def bits(s):
 while s:
  x=s&-s;s-=x;yield x.bit_length()-1
def move(s,p):return sum(1<<p[i] for i in bits(s))
# Singer cycle: multiplication by alpha for an irreducible cubic.
# For projective points order31 is prime; a nonidentity multiplication
# by a degree3 element cycles all points. Match incidence via row0.
for a,b,c in product(range(5),repeat=3):
 if any((t**3+a*t*t+b*t+c)%5==0 for t in range(5)):continue
 m=((0,0,-c%5),(1,0,-b%5),(0,1,-a%5))
 pm=perm(m);rp=[I[(1,0,0)]]
 for _ in range(30):rp.append(pm[rp[-1]])
 if len(set(rp))!=31:continue
 # Row i in original is left shift i of row0.
 for step in range(1,31):
  R=[rp[i*step%31] for i in range(31)]
  cp=[]
  for j in range(31):
   a0=sum(1<<R[i] for i in range(31) if rows[i]>>j&1)
   if a0 not in std:break
   cp.append(std.index(a0))
  if len(cp)==31:break
 else:continue
 break
else:raise RuntimeError('no Singer match')
assert len(set(cp))==31
assert all(((rows[i]>>j)&1)==(dot(V[R[i]],V[cp[j]])==0) for i in range(31) for j in range(31))
print('verified coordinates',R,cp,flush=True)
# Standard generators: cyclic axis permutation, elementary shear, diagonal
# multiplier2 (generator F5*). Conjugates generate all elementary matrices;
# diagonal gives all GL determinants.
gens=[perm(((0,1,0),(0,0,1),(1,0,0))),perm(((1,1,0),(0,1,0),(0,0,1))),perm(((2,0,0),(0,1,0),(0,0,1)))]
for p in gens:
 assert len(set(p))==31
 # maps lines to lines
 assert {move(s,p) for s in std}==set(std)
tri=sum(1<<I[v] for v in ((1,0,0),(0,1,0),(0,0,1)))
def closure(a):
 b=F
 for i in bits(a):b&=F^std[i]
 aa=F
 for j in bits(b):aa&=F^std[j]
 return aa,b
# Every cover <=17 includes a rectangle of area >=46. After maximal
# closure and possible global transpose choose its smaller side <=8.
# Since collinear subsets have area <=45, a noncollinear triple exists.
# PGL acts transitively on ordered noncollinear triples.
candidates={}
start=time.monotonic()
rest=list(bits(F^tri))
for n in range(3,9):
 for extra in combinations(rest,n-3):
  a=tri|sum(1<<i for i in extra)
  aa,b=closure(a)
  x,y=aa.bit_count(),b.bit_count()
  if aa==a and x<=y and x*y>=46:candidates[a]=b
print('anchored candidates',len(candidates),Counter((a.bit_count(),b.bit_count()) for a,b in candidates.items()),round(time.monotonic()-start,2),flush=True)
reps=[];todo=set(candidates);total=0
while todo:
 a=min(todo);b=candidates[a];seen={a};queue=deque([a])
 while queue:
  s=queue.popleft()
  for p in gens:
   z=move(s,p)
   if z not in seen:seen.add(z);queue.append(z)
 anchored=todo&seen;todo-=seen;total+=len(seen)
 r=dict(a=a,b=b,shape=[a.bit_count(),b.bit_count()],orbit=len(seen),anchored=len(anchored),
   original_a=sum(1<<i for i in range(31) if a>>R[i]&1),
   original_b=sum(1<<j for j in range(31) if b>>cp[j]&1))
 reps.append(r)
 print('orbit',len(reps),r['shape'],r['orbit'],r['anchored'],'remaining',len(todo),flush=True)
 Path('orbits.json').write_text(json.dumps(dict(rows=rows,coordinates=V,rowmap=R,colmap=cp,triangle=tri,generators=gens,anchored=len(candidates),reps=reps),indent=2)+'\n')
print('FINAL',len(reps),'orbits',total,'seconds',time.monotonic()-start,flush=True)
