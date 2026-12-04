"""Shared-prefix exact SAT with two exclusive cones.
General finite one-hot domain; normalize constants, duplicate masks,
unused gates and inter-output dependencies. Each shared gate reaches
both outputs. Each exclusive gate reaches its own output.
"""
import itertools,json,time,sys
from pathlib import Path
from pysat.solvers import Cadical195
from pysat.card import CardEnc,EncType
def enc(n,m,t,k,a,b,loF=0,loG=0,sym=True):
 N=n+m;M=n*m;F=(1<<M)-1;S=k-a-b
 assert min(a,b)>=1 and S>=0
 IN=[((1<<m)-1)<<(m*i) for i in range(n)]+[sum(1<<(m*i+j) for i in range(n)) for j in range(m)]
 nv=0;cs=[]
 def new():
  nonlocal nv
  nv+=1;return nv
 def add(*ls):
  if any(l is True for l in ls):return
  cs.append([l for l in ls if l is not False])
 def neg(x):return not x if isinstance(x,bool) else -x
 active=[new() for _ in range(k)]
 for i in range(S-1):add(-active[i+1],active[i])
 for i in range(S,k):add(active[i])
 floor=max(0,loF-a,loG-b)
 if floor>S:add()
 elif floor:add(active[floor-1])
 gs=[];uses=[{} for _ in range(N+k)]
 def one(xs,on):
  nonlocal nv
  e=CardEnc.atmost(xs,1,top_id=nv,encoding=EncType.seqcounter);nv=max(nv,e.nv);cs.extend(e.clauses)
  add(-on,*xs)
  for x in xs:add(-x,on)
 for i in range(k):
  phase=0 if i<S else 1 if i<S+a else 2
  allowed=list(range(N+min(i,S)))
  if phase==1:allowed+=list(range(N+S,N+i))
  if phase==2:allowed+=list(range(N+S+a,N+i))
  x={j:new() for j in allowed};y={j:new() for j in allowed};op=new()
  one(list(x.values()),active[i]);one(list(y.values()),active[i])
  for j in allowed:
   uses[j][i]=[x[j],y[j]]
   if j>=N:add(-x[j],active[j-N]);add(-y[j],active[j-N])
   for h in allowed:
    if h<=j:add(-x[j],-y[h])
  add(active[i],-op);gs.append((x,y,op))
 # Every shared gate must have a shared consumer or a consumer
 # in each exclusive phase. DAG induction proves exact membership.
 for i in range(k):
  u=uses[N+i]
  if i<S:
   for side in (1,2):
    add(-active[i],*[v for h,ls in u.items() if h<S or (S<=h<S+a if side==1 else h>=S+a) for v in ls])
  elif i not in (S+a-1,k-1):add(-active[i],*[v for ls in u.values() for v in ls])
 # At most one omitted row or column unless their patterns coincide.
 rows=[(t>>(m*i))&((1<<m)-1) for i in range(n)]
 cols=[sum((t>>(m*i+j)&1)<<i for i in range(n)) for j in range(m)]
 if len(set(rows))>1:
  for i in range(n):add(*[v for ls in uses[i].values() for v in ls])
 if len(set(cols))>1:
  for i in range(n,N):add(*[v for ls in uses[i].values() for v in ls])
 # Lex adjacent independent gates within the same phase.
 if sym:
  for l,r in [(0,S),(S,S+a-1),(S+a,k-1)]:
   for i in range(l,r-1):
    x,y,_=gs[i];u,v,_=gs[i+1]
    dep=[u[N+i],v[N+i]]
    for h in x:
     for j in u:
      if j<h:add(*dep,-x[h],-u[j])
     for q in y:
      for z in v:
       if z<q:add(*dep,-x[h],-u[h],-y[q],-v[z])
 w=[]
 for r in range(M):
  ws=[bool(x>>r&1) for x in IN]+[new() for _ in range(k)]
  for i,(x,y,op) in enumerate(gs):
   X,Y,Z=new(),new(),ws[N+i];add(active[i],-Z)
   for ss,B in [(x,X),(y,Y)]:
    for j,v in ss.items():add(-v,-B,ws[j]);add(-v,B,neg(ws[j]))
   add(-active[i],op,-Z,X);add(-active[i],op,-Z,Y);add(-active[i],op,Z,-X,-Y)
   add(-active[i],-op,Z,-X);add(-active[i],-op,Z,-Y);add(-active[i],-op,-Z,X,Y)
  add(ws[N+S+a-1] if t>>r&1 else -ws[N+S+a-1]);add(-ws[-1] if t>>r&1 else ws[-1]);w.append(ws)
 # Distinct, nonconstant active masks, different from every input.
 for i in range(k):
  z=[ws[N+i] for ws in w];on=active[i];add(-on,*z);add(-on,*map(neg,z))
  for j in range(N+i):
   if j<N:add(-on,*[ws[N+i] if not ws[j] else -ws[N+i] for ws in w]);continue
   ds=[]
   for ws in w:
    X,Y,Z=ws[N+i],ws[j],new();ds.append(Z)
    add(-Z,X,Y);add(-Z,-X,-Y);add(Z,-X,Y);add(Z,X,-Y)
   add(-on,-active[j-N],*ds)
 # Edge-level constant substitution on exclusive phases. The last
 # shared gate cannot feed either root if it must reach both roots.
 for i in range(S,k):
  side=1 if i<S+a else 0;x,y,_=gs[i]
  for j in x:
   for sel in (x[j],y[j]):
    add(-sel,*[ws[j] for r,ws in enumerate(w) if (t>>r&1)==side])
    add(-sel,*[neg(ws[j]) for r,ws in enumerate(w) if (t>>r&1)!=side])
 if S and (a==1 or b==1):
  # If there is sharing, both exclusive cones have >=2 gates.
  # Active shared prefix may be empty, so do not require sharing.
  add(-active[0])
 return cs,nv,gs,active,IN,(N+S+a-1,N+k-1)
def decode(m,gs,active,IN,outputs,t,F):
 w=IN[:];mp={i:i for i in range(len(w))};g=[]
 for i,(a,b,op) in enumerate(gs,len(IN)):
  if active[i-len(IN)] not in m:continue
  x=next(mp[j] for j,v in a.items() if v in m);y=next(mp[j] for j,v in b.items() if v in m)
  o='or' if op in m else 'and';mp[i]=len(w);g.append((o,x,y));w.append(w[x]|w[y] if o=='or' else w[x]&w[y])
 out=[mp[i] for i in outputs];assert [w[i] for i in out]==[t,F^t]
 return g,out
def solve(n,m,t,k,a,b,seconds,lf=0,lg=0):
 st=time.monotonic();cs,nv,gs,active,IN,outputs=enc(n,m,t,k,a,b,lf,lg)
 with Cadical195(bootstrap_with=cs) as s:
  while time.monotonic()-st<seconds:
   s.conf_budget(20000);r=s.solve_limited()
   if r is None:continue
   q=dict(a=a,b=b,k=k,status='sat' if r else 'solver_unsat',seconds=time.monotonic()-st,variables=nv,clauses=len(cs),stats=s.accum_stats())
   if r:
    g,out=decode(set(s.get_model()),gs,active,IN,outputs,t,(1<<(n*m))-1);q.update(gates=g,outputs=out,size=len(g))
   return q
  return dict(a=a,b=b,k=k,status='budget',seconds=time.monotonic()-st,variables=nv,clauses=len(cs),stats=s.accum_stats())
if __name__=='__main__':
 out=[];st=time.monotonic()
 for a,b in sorted(itertools.product(range(2,6),repeat=2),key=lambda q:(sum(q),q)):
  r=solve(4,4,1981,15,a,b,30,10,10);out.append(r);print(r,flush=True)
  Path('phase-results.json').write_text(json.dumps(out,indent=2)+'\n')
  if r['status']=='sat':break
 print('FINAL',len(out),time.monotonic()-st,flush=True)
