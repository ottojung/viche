"""Resolution DAG optimization across a finite symmetry-closed palette.
All clauses are ordinary literals encoded as disjunctions of equations.
A solver refusal is never a global lower bound. Explicit proof replay."""
import itertools as it,collections,time,json,random,sys
from pathlib import Path
from pysat.solvers import Cadical195
from pysat.card import ITotalizer
from bphp_drup import php,audit
N=10;A=set(map(frozenset,php(5,2)))
base=json.load(open('public156.json'))['proof']
def orbit(c):
 for p in it.permutations(range(5)):
  for swap in (0,1):
   for h in range(4):
    yield frozenset((2*p[(abs(l)-1)//2]+(((abs(l)-1)%2)^swap)+1)*((1 if l>0 else -1)*(-1 if h>>(((abs(l)-1)%2)^swap)&1 else 1)) for l in c)
def build():
 C=set(A);C.add(frozenset())
 for c,_ in base:
  c=frozenset(c)
  if c not in C:C.update(orbit(c))
 C=sorted(C,key=lambda c:(len(c),sorted(c)));ix={c:i for i,c in enumerate(C)}
 edges=[set() for _ in C];pos=collections.defaultdict(list);neg=collections.defaultdict(list)
 for i,c in enumerate(C):
  for l in c:(pos if l>0 else neg)[abs(l)].append(i)
 for v in pos:
  for a in pos[v]:
   ca=C[a]-{v}
   for b in neg[v]:
    z=ca|(C[b]-{-v});k=ix.get(z)
    if k is not None and k not in (a,b):edges[k].add((a,b,v))
 return C,edges,ix
def solve(secs):
 st=time.monotonic();C,E,ix=build();print('palette',len(C),'edges',sum(map(len,E)),round(time.monotonic()-st,2),flush=True)
 # Order via the public proof, its random symmetry transforms and
 # bottom-up shortest derivation depths. Each palette orientation
 # contains the accepted control. Optimize only this acyclic subset.
 # Exact all-edge SAT is too large; use only depth-nondecreasing edges.
 dep={ix[a]:0 for a in A}
 while len(dep)<len(C):
  todo={}
  for i,e in enumerate(E):
   if i in dep:continue
   ds=[max(dep[a],dep[b])+1 for a,b,_ in e if a in dep and b in dep]
   if ds:todo[i]=min(ds)
  if not todo:break
  dep.update(todo)
 print('reachable',len(dep),'max depth',max(dep.values()),flush=True)
 root=ix[frozenset()];assert root in dep
 baseline={ix[frozenset(c)]:i for i,(c,_) in enumerate(base)}
 order=sorted(dep,key=lambda i:(0,baseline[i]) if i in baseline else (1,dep[i],i))
 order.remove(root);order.append(root);rank={i:j for j,i in enumerate(order)}
 # Topological order: all baseline nodes first; use all acyclic edges.
 D={i:[(a,b,v) for a,b,v in E[i] if a in rank and b in rank and rank[a]<rank[i] and rank[b]<rank[i]] for i in order}
 ok=set()
 for i in order:
  D[i]=[e for e in D[i] if e[0] in ok and e[1] in ok]
  if C[i] in A or D[i]:ok.add(i)
 assert root in ok
 need={root};todo=[root]
 while todo:
  i=todo.pop()
  for a,b,_ in D[i]:
   for q in (a,b):
    if q not in need:need.add(q);todo.append(q)
 order=[i for i in order if i in need];idx={i:j+1 for j,i in enumerate(order)}
 print('acyclic nodes',len(order),'edges',sum(len(D[i]) for i in order),flush=True)
 # Use implication for existence of a parent pair and keep each
 # edge selector bounded by selected endpoints. Root is mandatory.
 cnf=[];ev={};nv=len(order)
 for i in order:
  if C[i] in A:continue
  vs=[]
  for a,b,v in D[i]:
   nv+=1;vs.append(nv);ev[nv]=(i,a,b,v)
   cnf.extend([[-nv,idx[i]],[-nv,idx[a]],[-nv,idx[b]]])
  cnf.append([-idx[i],*vs])
 cnf.append([idx[root]])
 best=156
 with ITotalizer(lits=list(idx.values()),ubound=best,top_id=nv) as t:
  cnf.extend(t.cnf.clauses);print('cnf',t.top_id,len(cnf),flush=True)
  with Cadical195(bootstrap_with=cnf) as s:
   while time.monotonic()-st<secs:
    s.conf_budget(20000);r=s.solve_limited(assumptions=[-t.rhs[best-1]])
    if r is None:continue
    if r is False:print('restricted UNSAT',best-1,flush=True);break
    model=set(s.get_model());hint={i:(a,b,v) for q,(i,a,b,v) in ev.items() if q in model}
    need={root};todo=[root]
    while todo:
     i=todo.pop()
     if C[i] in A:continue
     for q in hint[i][:2]:
      if q not in need:need.add(q);todo.append(q)
    seq=[i for i in order if i in need];mp={i:j for j,i in enumerate(seq)};g=[]
    for i in seq:
     h=None if C[i] in A else (mp[hint[i][0]],mp[hint[i][1]],hint[i][2])
     g.append((sorted(C[i]),h))
    assert audit(g,5,2)==len(g)<best;best=len(g)
    Path('orbit-best.json').write_text(json.dumps(dict(size=best,proof=g),indent=2)+'\n');print('best',best,flush=True)
    if best<=127:break
 print('FINAL',best,'seconds',round(time.monotonic()-st,2),flush=True)
if __name__=='__main__':solve(float(sys.argv[1]))
