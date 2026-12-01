"""Constructive gate elimination on a rectangular one-hot promise."""
import json,random,itertools,collections
from pathlib import Path
from core_library import mandatory
from missions.pnp.lbcert.generators.promise import gen as p

def cone(gates,out,n):
 used=set();todo=[out]
 while todo:
  x=todo.pop()
  if x in used:continue
  used.add(x)
  if n<=x<n+len(gates):todo.extend(gates[x-n][1])
 return used

def replay(n,m,w):
 gates,o=w
 assert 0<=o<n+m+len(gates)
 ans=0
 for i in range(n):
  for j in range(m):
   v=[int(i==a) for a in range(n)]+[int(j==b) for b in range(m)]
   for op,args in gates:
    assert op in ('and','or') and len(args)<=2 and all(0<=a<len(v) for a in args)
    v.append(int(all(v[a] for a in args) if op=='and' else any(v[a] for a in args)))
   ans|=v[o]<<(i*m+j)
 return ans

def restrict(n,m,w,rr,cc):
 g,o=w;used=cone(g,o,n+m);ni=len(rr)+len(cc)
 kept=list(rr)+[n+j for j in cc]
 # negative indices denote the constants zero and one, not wires.
 vals={i:kept.index(i) if i in kept else -1 for i in range(n+m)}
 out=[]
 for i,(op,args) in enumerate(g):
  v=n+m+i
  if v not in used:continue
  a=[vals[j] for j in args]
  neutral=-2 if op=='and' else -1
  absorbing=-1 if op=='and' else -2
  if absorbing in a:q=absorbing
  else:
   a=sorted(set(j for j in a if j!=neutral))
   if not a:q=neutral
   elif len(a)==1:q=a[0]
   else:q=ni+len(out);out.append((op,a))
  vals[v]=q
 if vals[o]<0:return None
 w0=(out,vals[o])
 live=cone(*w0,ni);vmap={i:i for i in range(ni)};g2=[]
 for i,(op,a) in enumerate(out):
  if ni+i in live:
   vmap[ni+i]=ni+len(g2);g2.append((op,[vmap[j] for j in a]))
 return g2,vmap[vals[o]]

def check(n,m,w,rr,cc):
 t=replay(n,m,w);mr,mc=mandatory(t,n,m)
 if not 0<t<(1<<(n*m))-1:return None
 used=cone(*w,n+m)
 assert set(mr)|{n+j for j in mc}<=used
 u=sum((t>>(i*m+j)&1)<<(a*len(cc)+b) for a,i in enumerate(rr) for b,j in enumerate(cc))
 if not 0<u<(1<<(len(rr)*len(cc)))-1:return None
 r=restrict(n,m,w,rr,cc);assert r is not None and replay(len(rr),len(cc),r)==u
 saved=len(set(mr)-set(rr))+len(set(mc)-set(cc))
 assert len(r[0])+saved<=len(w[0]),(t,u,saved,w,r)
 return len(w[0])-len(r[0]),saved

if __name__=='__main__':
 rng=random.Random(4923);tested=0;strict=0;mx=0
 # Small exhaustive family of binary formulas, constants and unary gates.
 for n,m in [(2,2),(2,3),(3,3),(6,6)]:
  for _ in range(1500):
   k=rng.randrange(1,18);g=[]
   for j in range(k):
    # Mixture of identity, constants, binary and repeated operands.
    a=[rng.randrange(n+m+j) for _ in range(rng.choices([0,1,2],[1,2,17])[0])]
    g.append((rng.choice(['and','or']),a))
   w=g,n+m+k-1
   rr=sorted(rng.sample(range(n),rng.randrange(1,n+1)))
   cc=sorted(rng.sample(range(m),rng.randrange(1,m+1)))
   r=check(n,m,w,rr,cc)
   if r is not None:tested+=1;strict+=r[0]>r[1];mx=max(mx,r[1])
 print('random nonconstant restrictions',tested,'strict extra savings',strict,'max required',mx,flush=True)
 rows=json.load(open('scan-results.json'))+json.load(open('priority.json'))
 seen=set();actual=[]
 for x in rows:
  w=x.get('witness')
  if not w or x['id'] in seen:continue
  seen.add(x['id'])
  assert replay(6,6,w)==x['table']
  for rr in itertools.combinations(range(6),4):
   for cc in itertools.combinations(range(6),4):
    r=check(6,6,w,rr,cc)
    if r is not None:actual.append(r)
 print('actual witnesses',len(seen),'nonconstant core restrictions',len(actual),'all passed',flush=True)
 Path('restriction-controls.json').write_text(json.dumps(dict(random=tested,strict=strict,max_required=mx,witnesses=len(seen),actual=len(actual)),indent=2)+'\n')
