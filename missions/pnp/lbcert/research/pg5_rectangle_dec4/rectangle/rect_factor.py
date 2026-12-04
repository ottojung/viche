"""Direct exact Boolean factorization, with maximality and label symmetry.
SAT witnesses independently replay all cells. Refusals are not certificates."""
import json,time,sys,threading,random
from pathlib import Path
from pysat.solvers import Cadical195,Glucose4
from general_core import atomic
def build(rows,nc,k,seed=0,lex=True,closed=True):
 nr=len(rows);clauses=[];nv=0
 def new():
  nonlocal nv
  nv+=1;return nv
 R=[[new() for h in range(k)] for i in range(nr)]
 C=[[new() for h in range(k)] for j in range(nc)]
 for i,r in enumerate(rows):
  for j in range(nc):
   if r>>j&1:
    for h in range(k):clauses.append([-R[i][h],-C[j][h]])
   else:
    zs=[]
    for h in range(k):
     z=new();zs.append(z);a,b=R[i][h],C[j][h]
     # Only implication needed: cover literal forces both memberships.
     clauses.extend([[-z,a],[-z,b]])
    clauses.append(zs)
 if closed:
  for h in range(k):
   for i,r in enumerate(rows):
    clauses.append([R[i][h]]+[C[j][h] for j in range(nc) if r>>j&1])
   for j in range(nc):
    clauses.append([C[j][h]]+[R[i][h] for i,r in enumerate(rows) if r>>j&1])
 if lex:
  # Lex order among rectangles, not geometric symmetry of the cover.
  # Equality prefix p -> if a and b differ, require a=1,b=0.
  order=list(range(nr));random.Random(seed).shuffle(order)
  for h in range(k-1):
   prefix=None
   for i in order:
    a,b=R[i][h],R[i][h+1];pre=[] if prefix is None else [-prefix]
    clauses.append(pre+[a,-b])
    q=new()
    if prefix is not None:clauses.append([-q,prefix])
    clauses.extend([[-q,-a,b],[-q,a,-b],pre+[-a,-b,q],pre+[a,b,q]])
    prefix=q
 return R,C,clauses,nv
def audit(rows,nc,boxes,k):
 assert len(boxes)<=k
 for i,r in enumerate(rows):
  val=0
  for a,b in boxes:
   assert 0<=a<1<<len(rows) and 0<=b<1<<nc
   if a>>i&1:assert not r&b;val|=b
  assert val==((1<<nc)-1)^r,(i,val,r)
 return True
def solve(rows,nc,k,solver='cadical',seconds=240,seed=0,closed=True,lex=True):
 R,C,clauses,nv=build(rows,nc,k,seed,lex,closed)
 print('CNF',solver,k,nv,len(clauses),'maximal',closed,'lex',lex,flush=True)
 st=time.monotonic()
 with (Cadical195 if solver=='cadical' else Glucose4)(bootstrap_with=clauses) as s:
  # Finite conflict slices for CaDiCaL, interrupt for Glucose.
  if solver=='cadical':
   res=None
   while time.monotonic()-st<seconds:
    s.conf_budget(25000);res=s.solve_limited()
    if res is not None:break
  else:
   timer=threading.Timer(seconds,s.interrupt);timer.start()
   try:res=s.solve_limited(expect_interrupt=True)
   finally:timer.cancel();timer.join()
  result=dict(status='sat' if res is True else 'solver_unsat' if res is False else 'budget',seconds=time.monotonic()-st,vars=nv,clauses=len(clauses))
  if res is True:
   model=set(s.get_model());boxes=[]
   for h in range(k):
    a=sum(1<<i for i in range(len(rows)) if R[i][h] in model)
    b=sum(1<<j for j in range(nc) if C[j][h] in model)
    if a and b:boxes.append((a,b))
   assert audit(rows,nc,boxes,k);result['boxes']=boxes
 return result
def controls():
 for rows,nc,k,expect in [([0,0],2,1,True),([1,2],2,1,False),([1,2],2,2,True),([0,1,2],2,2,True)]:
  a=solve(rows,nc,k,seconds=2);assert (a['status']=='sat')==expect,(rows,k,a)
 print('tiny factor controls passed',flush=True)
if __name__=='__main__':
 controls();d=json.load(open('rect-input.json'))
 name=sys.argv[1] if len(sys.argv)>1 else 'cadical'
 k=int(sys.argv[2]) if len(sys.argv)>2 else d['k']
 a=solve(d['rows'],d['nc'],k,solver=name,seconds=300,seed=20261202)
 print('RESULT',a,flush=True);atomic('rect-'+name+'-'+str(k)+'.json',a)
