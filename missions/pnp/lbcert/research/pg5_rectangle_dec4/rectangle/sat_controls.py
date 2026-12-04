"""Brute force oracle for anchored SAT with exact shapes and area budget."""
from itertools import combinations_with_replacement,product
from random import Random
from pysat.solvers import Glucose4
from anchored_sat import encode
from rect_factor import audit
r=Random(4301);cases=0;counts=[0,0]
for n in (2,3,4):
 F=(1<<n)-1
 for t in range(24):
  rows=[r.randrange(1<<n) for i in range(n)]
  rectangles=[]
  for a,b in product(range(1,F+1),repeat=2):
   c=F
   for i in range(n):
    if a>>i&1:c&=F^rows[i]
   if c!=b:continue
   c=sum(1<<i for i in range(n) if not rows[i]&b)
   if c==a:rectangles.append((a,b))
  if not rectangles:continue
  area=lambda z:z[0].bit_count()*z[1].bit_count()
  shapes=[(a.bit_count(),b.bit_count()) for a,b in rectangles]
  for aa,bb in r.sample(rectangles,min(4,len(rectangles))):
   M=area((aa,bb));k=r.randrange(2,5)
   pool=[z for z in rectangles if area(z)<=M]
   for amin in (0,r.randrange(1,k*M+1)):
    def covers(boxes):
     for i,mask in enumerate(rows):
      z=0
      for a,b in boxes:
       if a>>i&1:z|=b
      if z!=F^mask:return False
     return True
    want=any(sum(map(area,boxes))>=amin and covers(boxes) for rest in combinations_with_replacement(pool,k-1) for boxes in [((aa,bb),)+rest])
    anchor=dict(original_a=aa,original_b=bb,shape=[aa.bit_count(),bb.bit_count()])
    R,C,cs,nv,dims=encode(rows,k,anchor,shapes,area_min=amin)
    with Glucose4(bootstrap_with=cs) as s:
     got=s.solve()
     assert got==want,(n,rows,anchor,k,amin,got,want)
     if got:
      model=set(s.get_model());boxes=[(sum(1<<i for i in range(n) if R[i][h] in model),sum(1<<i for i in range(n) if C[i][h] in model)) for h in range(k)]
      assert audit(rows,n,boxes,k) and sum(map(area,boxes))>=amin
      assert boxes[0]==(aa,bb) and all(z in pool for z in boxes)
    counts[got]+=1;cases+=1
print('brute force anchored SAT controls',cases,'unsat/sat',counts)
