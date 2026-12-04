"""Exact closed-rectangle SAT by largest-anchor orbit.
Area-budget propagation via unary prefix thresholds. Native solver
outcomes not Lean proof receipts. All SAT witnesses independently replay."""
import json,sys,time,threading,random
from pathlib import Path
from pysat.solvers import Glucose4
from pysat.card import ITotalizer,CardEnc,EncType
from rect_factor import build,audit
def encode(rows,k,anchor,shapes,area_min=845):
 nr=nc=len(rows);M=anchor['shape'][0]*anchor['shape'][1];D=k*M-area_min
 # no lex involving anchor: fixed independent of other rectangles.
 R,C,cs,nv=build(rows,nc,k,lex=False,closed=True)
 def new():
  nonlocal nv
  nv+=1;return nv
 def add(*ls):cs.append(list(ls))
 A,B=anchor['original_a'],anchor['original_b']
 for i in range(nr):add(R[i][0] if A>>i&1 else -R[i][0])
 for j in range(nc):add(C[j][0] if B>>j&1 else -C[j][0])
 # Lex order by row mask among remaining rectangle labels.
 for h in range(1,k-1):
  prefix=None
  for i in range(nr):
   a,b=R[i][h],R[i][h+1];pre=[] if prefix is None else [-prefix]
   cs.append(pre+[a,-b]);q=new()
   if prefix is not None:add(-q,prefix)
   cs.extend([[-q,-a,b],[-q,a,-b],pre+[-a,-b,q],pre+[a,b,q]])
   prefix=q
 dims=sorted({(a,b) for x,y in shapes if x*y<=M and M-x*y<=D for a,b in [(x,y),(y,x)]})
 flags=[]
 for h in range(1,k):
  sizes=[]
  for xs in ([R[i][h] for i in range(nr)],[C[j][h] for j in range(nc)]):
   with ITotalizer(lits=xs,ubound=nr-1,top_id=nv) as z:
    cs.extend(z.cnf.clauses);nv=max(nv,z.top_id);sizes.append(list(z.rhs))
  # Totalizer outputs >=a; upper bound is exact. For lower bound,
  # totalizer is forward-only and may be set true spuriously, so use
  # separate totalizer on complemented inputs to encode >=a as
  # at-most nr-a false bits. This avoids an invalid shape encoding.
  inv=[]
  for xs in ([R[i][h] for i in range(nr)],[C[j][h] for j in range(nc)]):
   with ITotalizer(lits=[-x for x in xs],ubound=nr-1,top_id=nv) as z:
    cs.extend(z.cnf.clauses);nv=max(nv,z.top_id);inv.append(list(z.rhs))
  sf=[]
  for a,b in dims:
   f=new();sf.append((f,M-a*b))
   for t,w in enumerate((a,b)):
    if w<nr:add(-f,-sizes[t][w]) # not >=w+1
    if w>0:add(-f,-inv[t][nr-w]) # not >=nr-w+1 false
  xs=[f for f,d in sf]
  e=CardEnc.equals(xs,1,top_id=nv,encoding=EncType.seqcounter)
  cs.extend(e.clauses);nv=max(nv,e.nv);flags.append(sf)
 # Prefix cost >=d, one-way propagation sufficient for exact feasibility.
 old=None
 for sf in flags:
  cur=[new() for _ in range(D+1)] # cur[d] means cost >=d+1
  for d in range(D):add(-cur[d+1],cur[d])
  for f,v in sf:
   if v>D:add(-f);continue
   if v:add(-f,cur[v-1])
   if old:
    for i in range(D+1):
     if i+v>D:add(-f,-old[i])
     else:add(-f,-old[i],cur[i+v])
  add(-cur[D])
  old=cur
 return R,C,cs,nv,dims
def solve(d,shape_data,i,seconds=110):
 r=d['reps'][i];k=17;rows=d['rows'];R,C,cs,nv,dims=encode(rows,k,r,shape_data['shapes'])
 print('case',i,'shape',r['shape'],'dims',len(dims),'vars',nv,'clauses',len(cs),flush=True)
 st=time.monotonic()
 with Glucose4(bootstrap_with=cs) as solver:
  timer=threading.Timer(seconds,solver.interrupt);timer.start()
  try:res=solver.solve_limited(expect_interrupt=True)
  finally:timer.cancel();timer.join()
  out=dict(index=i,shape=r['shape'],status='sat' if res is True else 'solver_unsat' if res is False else 'budget',seconds=time.monotonic()-st,vars=nv,clauses=len(cs))
  if res:
   model=set(solver.get_model());boxes=[]
   for h in range(k):
    a=sum(1<<j for j in range(31) if R[j][h] in model)
    b=sum(1<<j for j in range(31) if C[j][h] in model)
    boxes.append((a,b))
   assert audit(rows,31,boxes,k)
   assert all(0<a and 0<b and a.bit_count()*b.bit_count()<=r['shape'][0]*r['shape'][1] for a,b in boxes)
   assert sum(a.bit_count()*b.bit_count() for a,b in boxes)>=845
   assert boxes[0]==(r['original_a'],r['original_b'])
   out['boxes']=boxes
 return out
if __name__=='__main__':
 d=json.load(open('orbits.json'));s=json.load(open('closed-shapes.json'));out=[]
 indices=map(int,sys.argv[1:]) if len(sys.argv)>1 else [i for i,r in enumerate(d['reps']) if r['shape'][0]*r['shape'][1]>50]
 for i in indices:
  r=solve(d,s,i);out.append(r);print('RESULT',r,flush=True)
  Path('anchored-sat.json').write_text(json.dumps(out,indent=2)+'\n')
  if r['status']=='sat':break
