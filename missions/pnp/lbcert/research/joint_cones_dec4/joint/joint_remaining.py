"""Exact SAT encoding of a monotone 4x4 one-hot table and its complement.
Constructive witnesses always replayed. Solver UNSAT is not a Lean receipt.
See JOINT-REDUCTION.md for normalization assumptions.
"""
import sys,random,json,time,threading
from pathlib import Path
from pysat.solvers import Cadical195,Glucose4
from pysat.card import CardEnc,EncType
def configure(n,m):
 global NR,NC,N,M,F,IN
 NR,NC=n,m;N=n+m;M=n*m;F=(1<<M)-1
 IN=[((1<<m)-1)<<(m*i) for i in range(n)]+[sum(1<<(m*i+j) for i in range(n)) for j in range(m)]
configure(4,4)
def replay(g,out,t):
 w=IN[:]
 for op,a,b in g:
  assert 0<=a<len(w) and 0<=b<len(w) and op in ('and','or')
  w.append(w[a]&w[b] if op=='and' else w[a]|w[b])
 assert [w[i] for i in out]==[t,F^t]
 return w
def encode(t,k,sym=True,distinct=True):
 assert 2<=k
 nv=0;cs=[]
 def new():
  nonlocal nv
  nv+=1;return nv
 def add(*ls):
  if any(l is True for l in ls):return
  cs.append([l for l in ls if l is not False])
 def neg(x):return not x if isinstance(x,bool) else -x
 def exactly1(xs,on):
  nonlocal nv
  e=CardEnc.atmost(xs,1,top_id=nv,encoding=EncType.seqcounter)
  nv=max(nv,e.nv);cs.extend(e.clauses)
  add(-on,*xs)
  for x in xs:add(-x,on)
 # active prefix internal nodes; last two outputs active
 active=[new() for i in range(k)]
 for i in range(k-3):add(-active[i+1],active[i])
 add(active[-2]);add(active[-1])
 gs=[];use=[[] for i in range(N+k)]
 for i in range(k):
  # Last output need not read first output by complementary-output lemma.
  nw=N+i-(i==k-1)
  a=[new() for _ in range(nw)];b=[new() for _ in range(nw)];op=new()
  exactly1(a,active[i]);exactly1(b,active[i])
  for j in range(nw):
   use[j].extend([a[j],b[j]])
   if j>=N:
    add(-a[j],active[j-N]);add(-b[j],active[j-N])
   for h in range(j+1):add(-a[j],-b[h])
  gs.append((a,b,op))
  # Inactive gates use op=false; semantic wire=0 below.
  add(active[i],-op)
 # All active internal gates and necessary selectors used.
 for i in range(k-2):add(-active[i],*use[N+i])
 rows=[(t>>(NC*i))&((1<<NC)-1) for i in range(NR)]
 cols=[sum((t>>(NC*i+j)&1)<<i for i in range(NR)) for j in range(NC)]
 if len(set(rows))>1:
  for i in range(NR):add(*use[i])
 if len(set(cols))>1:
  for i in range(NR,N):add(*use[i])
 # Equal-height independent gates commute. Optional structural order:
 # if j and j+1 are consecutive active internal gates and neither reads
 # its predecessor, sort by first operand (then second), with no constraint
 # on output gates. This can be realized by a lexicographically smallest
 # topological ordering of an equivalent minimal circuit.
 if sym:
  for i in range(k-3):
   a,b,op=gs[i];c,d,oq=gs[i+1]
   dep=[c[N+i],d[N+i]]
   for x in range(len(a)):
    for y in range(x):
     add(*dep,-a[x],-c[y])
    # when first inputs equal, compare second
    for j in range(len(b)):
     for h in range(j):add(*dep,-a[x],-c[x],-b[j],-d[h])
 # Full semantic truth-table.
 wrows=[]
 for r in range(M):
  w=[bool(t0>>r&1) for t0 in IN]+[new() for _ in range(k)]
  for i,(a,b,op) in enumerate(gs):
   x,y,z=new(),new(),w[N+i]
   add(active[i],-z)
   for ss,xx in [(a,x),(b,y)]:
    for j,s in enumerate(ss):
     add(-s,-xx,w[j]);add(-s,xx,neg(w[j]))
   # op true: OR; false: AND.
   add(-active[i],op,-z,x);add(-active[i],op,-z,y);add(-active[i],op,z,-x,-y)
   add(-active[i],-op,z,-x);add(-active[i],-op,z,-y);add(-active[i],-op,-z,x,y)
  add(w[-2] if t>>r&1 else -w[-2]);add(-w[-1] if t>>r&1 else w[-1])
  wrows.append(w)
 # Semantically distinct nonconstant active gates (canonical simplification).
 if distinct:
  for i in range(N,N+k):
   a=active[i-N];ws=[w[i] for w in wrows]
   add(-a,*ws);add(-a,*[-v for v in ws])
   for j in range(i):
    if j<N:add(-a,*[w[i] if not w[j] else -w[i] for w in wrows]);continue
    ds=[]
    for w in wrows:
     x,y,z=w[i],w[j],new();ds.append(z)
     add(-z,x,y);add(-z,-x,-y);add(z,-x,y);add(z,x,-y)
    add(-a,-active[j-N],*ds)

 # Exact cone membership, with edge-level constant substitution pruning.
 reach=[[new() for _ in range(2)] for i in range(N+k)]
 consumer=[[[],[]] for i in range(N+k)]
 for i,(a,b,op) in enumerate(gs):
  for j in range(len(a)):
   for side in range(2):
    h=new();r=reach[N+i][side]
    add(-h,r);add(-h,a[j],b[j])
    add(-a[j],-r,h);add(-b[j],-r,h)
    consumer[j][side].append(h)
    add(-h,reach[j][side])
    # If consumer lies only in this cone, an input zero on all
    # positives or one on all negatives could be replaced by a
    # constant, reducing its gate. This is a minimality property.
    exc=[-h,reach[N+i][1-side]]
    pos=[r0 for r0 in range(M) if (t>>r0&1)==(1-side)]
    neg0=[r0 for r0 in range(M) if (t>>r0&1)==side]
    add(*exc,*[wrows[r0][j] for r0 in pos])
    add(*exc,*[neg(wrows[r0][j]) for r0 in neg0])
 for j in range(N+k-2):
  for side in range(2):add(-reach[j][side],*consumer[j][side])
  if j>=N:
   add(-active[j-N],*reach[j])
   for r in reach[j]:add(-r,active[j-N])
 add(reach[-2][0]);add(-reach[-2][1])
 add(reach[-1][1]);add(-reach[-1][0])

 # Previously established numerical conditional exclusions: G cone
 # <=8 impossible in total <=15. F lower10 independently known.
 if t==1981 and k==15:
  for side,bound in [(0,10),(1,9)]:
   e=CardEnc.atleast([x[side] for x in reach[N:]],bound,top_id=nv,encoding=EncType.seqcounter)
   nv=max(nv,e.nv);cs.extend(e.clauses)
 return cs,nv,gs,active
def decode(model,gs,active,t):
 g=[];mp={i:i for i in range(N)}
 for i,(a,b,op) in enumerate(gs):
  if active[i] not in model:continue
  x=next(j for j,v in enumerate(a) if v in model);y=next(j for j,v in enumerate(b) if v in model)
  mp[N+i]=N+len(g);g.append(('or' if op in model else 'and',mp[x],mp[y]))
 o=[mp[N+len(gs)-2],mp[N+len(gs)-1]]
 replay(g,o,t)
 return g,o
def solve(t,k,seconds,seed=0,sym=True,distinct=True,solver='cadical'):
 st=time.monotonic();cs,nv,gs,a=encode(t,k,sym,distinct)
 print('encoding',t,k,len(cs),nv,'sym',sym,'distinct',distinct,flush=True)
 rng=random.Random(seed);rng.shuffle(cs);stats={}
 S=Cadical195 if solver=='cadical' else Glucose4
 with S(bootstrap_with=cs) as s:
  while time.monotonic()-st<seconds:
   s.conf_budget(30000);r=s.solve_limited()
   if r is None:continue
   if r:
    g,o=decode(set(s.get_model()),gs,a,t)
    return dict(table=t,k=k,status='witness',gates=g,outputs=o,size=len(g),seconds=time.monotonic()-st,variables=nv,clauses=len(cs),stats=s.accum_stats())
   return dict(table=t,k=k,status='solver_unsat',seconds=time.monotonic()-st,variables=nv,clauses=len(cs),stats=s.accum_stats())
  return dict(table=t,k=k,status='budget',seconds=time.monotonic()-st,variables=nv,clauses=len(cs),stats=s.accum_stats())
if __name__=='__main__':
 t,k,s=map(int,sys.argv[1:4]);res=solve(t,k,s,seed=k+t)
 Path(f'joint-remaining-{t}-{k}.json').write_text(json.dumps(res,indent=2)+'\n');print('RESULT',res,flush=True)
