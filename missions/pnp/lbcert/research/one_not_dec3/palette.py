"""Global optimization over a finite palette of explicit ordinary-resolution
derivation edges. Acyclic by construction; selected clauses are independently
replayed. A negative SAT result refers only to this finite ordered palette."""
import random,sys,time,itertools,json,collections,threading
from pathlib import Path
from resolution import php,audit
from hall_proof import load_lean,hall
from pysat.solvers import Cadical195
from pysat.card import CardEnc,EncType
def permute(w,p,h,rng):
 r=list(range(p));s=list(range(h));rng.shuffle(r);rng.shuffle(s)
 def mp(l):
  i,j=divmod(abs(l)-1,h);return (r[i]*h+s[j]+1)*(1 if l>0 else -1)
 return [(sorted(map(mp,c)), None if a is None else (a[0],a[1],mp(a[2]))) for c,a in w]
def palette(p,h,count,seed):
 rng=random.Random(seed);base=load_lean((Path(__file__).resolve().parents[2]/'generators'/'phpcert')/f'cert_{p}_{h}.lean',p,h)
 clauses=[];ix={};edges=[];axioms=set(map(frozenset,php(p,h)))
 def add(c):
  c=frozenset(c)
  if c not in ix:ix[c]=len(clauses);clauses.append(c);edges.append(set())
  return ix[c]
 for c in sorted(axioms,key=lambda c:sorted(c)):add(c)
 def insert(w):
  local=[]
  for c,a in w:
   i=add(c);local.append(i)
   if a is None:continue
   x,y,v=a;x,y=local[x],local[y]
   if x<i and y<i:edges[i].add((x,y,v))
 # Empty clause is put last after constructing palette, not frozen early.
 # The baseline edges are retained; later edges may use any earlier palette
 # nodes. Collect all empty derivations separately.
 last=[]
 def collect(w):
  insert(w[:-1]);a=w[-1][1];assert not w[-1][0]
  last.append((ix[frozenset(w[a[0]][0])],ix[frozenset(w[a[1]][0])],a[2]))
 collect(base)
 for i in range(count):
  w=permute(base,p,h,rng) if i%5 else hall(p,h,rng)
  audit(w,p,h);collect(w)
 z=add([]);edges[z].update(last)
 # Complete all direct resolution edges between the existing palette clauses.
 # Index by pivot, and only accept edges preserving the order.
 pos=collections.defaultdict(list);neg=collections.defaultdict(list)
 for i,c in enumerate(clauses):
  for l in c:(pos if l>0 else neg)[abs(l)].append(i)
 for v in pos:
  for a in pos[v]:
   A=clauses[a]-{v}
   for b in neg[v]:
    C=A|(clauses[b]-{-v});i=ix.get(C)
    if i is not None and a<i and b<i:edges[i].add((a,b,v))
 # Drop nodes without any route to a proof (acyclic forward reachability),
 # then trim to the backwards cone of the empty clause.
 ok=set()
 for i,c in enumerate(clauses):
  edges[i]={q for q in edges[i] if q[0] in ok and q[1] in ok}
  if c in axioms or edges[i]:ok.add(i)
 assert z in ok
 cone={z};todo=[z]
 while todo:
  i=todo.pop()
  for a,b,_ in edges[i]:
   for j in (a,b):
    if j not in cone:cone.add(j);todo.append(j)
 ids=sorted(cone);mp={a:i for i,a in enumerate(ids)}
 return [clauses[i] for i in ids],[[ (mp[a],mp[b],v) for a,b,v in sorted(edges[i])] for i in ids]
def solve(p,h,count,seconds,seed):
 st=time.monotonic();c,e=palette(p,h,count,seed);n=len(c)
 print('palette',n,'edges',sum(map(len,e)),'seconds',round(time.monotonic()-st,2),flush=True)
 ax=set(map(frozenset,php(p,h)));cnf=[];edge_vars={};v=n
 for i,cl in enumerate(c):
  if cl in ax:continue
  ev=[]
  for a,b,pivot in e[i]:
   v+=1;ev.append(v);edge_vars[v]=(i,a,b,pivot)
   cnf.extend([[-v,i+1],[-v,a+1],[-v,b+1]])
  cnf.append([-(i+1),*ev])
 cnf.append([n]);best=157 if p==5 else 58
 # Incremental cardinality over selected clauses. Build once with an
 # iterative totalizer; strict smaller proof is searched first.
 from pysat.card import ITotalizer
 with ITotalizer(lits=list(range(1,n+1)),ubound=best,top_id=v) as tot:
  cnf.extend(tot.cnf.clauses)
  with Cadical195(bootstrap_with=cnf) as solver:
   end=time.monotonic()+seconds
   while time.monotonic()<end:
    lim=best-1
    # totalizer rhs[i] means at least i+1 inputs selected
    solver.conf_budget(100000)
    ans=solver.solve_limited(assumptions=[-tot.rhs[lim]],expect_interrupt=True)
    if ans is None:
     if int(time.monotonic()-st)%20<2:print('search',lim,round(time.monotonic()-st,1),flush=True)
     continue
    if ans is False:
     print('palette lower bound',best,'only within ordered candidate palette',flush=True);break
    model=set(solver.get_model());selected={i for i in range(n) if i+1 in model}
    hints={i:(a,b,pivot) for q,(i,a,b,pivot) in edge_vars.items() if q in model}
    # Traverse only the actually needed proof; every dependency is earlier.
    need=set();stack=[n-1]
    while stack:
     i=stack.pop()
     if i in need:continue
     assert i in selected;need.add(i)
     if c[i] not in ax:stack.extend(hints[i][:2])
    ids=sorted(need);mp={i:j for j,i in enumerate(ids)};w=[]
    for i in ids:
     if c[i] in ax:why=None
     else:a,b,pivot=hints[i];why=(mp[a],mp[b],pivot)
     w.append((sorted(c[i]),why))
    assert audit(w,p,h)==len(w)<best
    best=len(w);Path(f'palette-{p}-{h}-{seed}.json').write_text(json.dumps(dict(p=p,h=h,length=best,proof=w,seed=seed,palette=n,edges=sum(map(len,e))),indent=2)+'\n')
    print('improved',best,'seconds',round(time.monotonic()-st,1),flush=True)
    if p==5 and best<=123:break
 print('FINAL',best,flush=True)
if __name__=='__main__':solve(*map(int,sys.argv[1:6]))
