"""Exact full-truth-table observability care rewrites, monotone gates."""
import json,random,time,itertools as it
from pathlib import Path
N=15;M=1<<N;F=(1<<M)-1
IN=[sum(((1<<(1<<i))-1)<<(j+(1<<i)) for j in range(0,M,2<<i)) for i in range(N)]
T=int(Path('table.hex').read_text(),16)
def opv(op,a,b):return a&b if op=='and' else a|b
def norm(g):
 return [tuple(x) if len(x)==3 else (x[0],*x[1]) for x in g]
def replay(g,o,cut=-1,value=0):
 w=IN[:]
 for i,(op,a,b) in enumerate(g,N):w.append(value if i==cut else opv(op,w[a],w[b]))
 return w[o],w
def load(p):
 d=json.load(open(p));return norm(d['gates']),d['out']
def compact(g,o,cut=-1,expr=None):
 w=IN[:];ix={x:i for i,x in enumerate(w)};gg=[];mp={i:i for i in range(N)}
 def add(op,a,b):
  z=opv(op,w[a],w[b])
  if z in ix:return ix[z]
  k=len(w);ix[z]=k;w.append(z);gg.append((op,a,b));return k
 def visit(i):
  if i in mp:return mp[i]
  if i==cut:
   def ev(e):
    if isinstance(e,int):return visit(e)
    return add(e[0],ev(e[1]),ev(e[2]))
   v=ev(expr)
  else:
   op,a,b=g[i-N];v=add(op,visit(a),visit(b))
  mp[i]=v;return v
 z=visit(o);assert w[z]==T
 return gg,z
def cones(g):
 c=[0]*N
 for i,(_,a,b) in enumerate(g,N):c.append(c[a]|c[b]|(1<<i))
 return c
def rest(g,o,cut):
 seen=0;q=[o]
 while q:
  i=q.pop()
  if i<N or i==cut or seen>>i&1:continue
  seen|=1<<i;q+=g[i-N][1:]
 return seen
def candidates(g,o,rng):
 _,w=replay(g,o);c=cones(g)
 for i in sorted(range(N,N+len(g)),key=lambda i:(-(c[i]&~rest(g,o,i)).bit_count(),rng.random()))[:65]:
  r=rest(g,o,i);old=len(g);budget=old-r.bit_count()
  if budget<2:continue
  u,_=replay(g,o,i,0);v,_=replay(g,o,i,F);care=u^v;target=w[i]&care
  if not care:
   yield i,0;continue
  aa=[j for j in range(len(w)) if not (c[j]>>i&1)]
  a0=[(j,w[j]&care,c[j]&~r) for j in aa]
  rng.shuffle(a0)
  for j,z,cj in a0:
   if z==target and cj.bit_count()<budget:yield i,j;break
  else:
   for op in ('and','or'):
    pool=[(j,z,cj) for j,z,cj in a0 if ((z&target)==target if op=='and' else (z|target)==target) and cj.bit_count()+1<budget]
    for (a,x,ca),(b,y,cb) in it.combinations(pool,2):
     if (ca|cb).bit_count()+1<budget and opv(op,x,y)==target:
      yield i,(op,a,b);break
    else:continue
    break
def search():
 rng=random.Random(4124);g,o=load('factor-best.json') if Path('factor-best.json').exists() else load('public150.json')
 assert replay(g,o)[0]==T
 start=time.monotonic();n=0
 while time.monotonic()-start<190:
  for i,e in candidates(g,o,rng):
   gg,oo=compact(g,o,i,e)
   if len(gg)<len(g):
    g,o=gg,oo;n+=1;print('rewrite',n,'size',len(g),'cut',i,'expr',e,flush=True)
    Path('care-best.json').write_text(json.dumps(dict(size=len(g),gates=g,out=o),indent=2)+'\n');break
  else:break
 print('FINAL',len(g),'rewrites',n,flush=True)
def deeper(g,o,rng,end):
 _,w=replay(g,o);c=cones(g)
 cuts=[(i,rest(g,o,i)) for i in range(N,N+len(g))]
 rng.shuffle(cuts);cuts.sort(key=lambda q:q[1].bit_count())
 for i,r in cuts:
  if time.monotonic()>end:return
  budget=len(g)-r.bit_count()
  if budget<3:continue
  u,_=replay(g,o,i,0);v,_=replay(g,o,i,F);care=u^v;target=w[i]&care
  aa=[(j,w[j]&care,c[j]&~r) for j in range(len(w)) if not c[j]>>i&1]
  rng.shuffle(aa)
  for op in ('and','or'):
   # a AND (b OR c) or a OR (b AND c)
   inn='or' if op=='and' else 'and'
   for a,x,ca in aa:
    if time.monotonic()>end:return
    if ca.bit_count()+2>=budget:continue
    if op=='and':
     if x&target!=target:continue
     sub=x
    else:
     if x|target!=target:continue
     sub=care^x
    want=target&sub
    pool=[]
    for b,y,cb in aa:
     z=y&sub
     if ((z|want)==want if inn=='or' else (z&want)==want) and (ca|cb).bit_count()+2<budget:
      pool.append((b,z,cb))
    for (b,y,cb),(d,z,cd) in it.combinations(pool,2):
     if (ca|cb|cd).bit_count()+2<budget and opv(inn,y,z)==want:
      yield i,(op,a,(inn,b,d));break
    else:continue
    break
def deepsearch():
 rng=random.Random(8914);end=time.monotonic()+180
 paths=['care-best.json','factor-best.json','public150.json'];pool=[]
 for p in paths:
  if Path(p).exists():
   g,o=load(p);assert replay(g,o)[0]==T;pool.append((g,o))
 best=min(len(g) for g,o in pool);n=0
 for g,o in pool:
  while time.monotonic()<end:
   found=False
   for i,e in it.chain(candidates(g,o,rng),deeper(g,o,rng,end)):
    gg,oo=compact(g,o,i,e)
    if len(gg)<len(g):
     g,o=gg,oo;n+=1;found=True
     print('rewrite',n,len(g),i,e,flush=True)
     if len(g)<best:
      best=len(g);Path('deep-best.json').write_text(json.dumps(dict(size=best,gates=g,out=o),indent=2)+'\n')
     break
   if not found:break
 print('FINAL',best,'rewrites',n,flush=True)
deepsearch()
