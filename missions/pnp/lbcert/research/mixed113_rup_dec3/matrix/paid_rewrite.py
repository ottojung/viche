"""Paid AND/OR/NOT promise-domain neutral and two-level care rewrites.
Every retained circuit is replayed on all promised rows. Research only."""
from pathlib import Path
import json,random,time,sys,itertools,collections
from missions.pnp.lbcert.generators.promise import gen as p
N=12;FULL=(1<<36)-1
IN=[63<<(6*i) for i in range(6)]+[sum(1<<(i*6+j) for i in range(6)) for j in range(6)]
def val(op,vs):
 if op=='n':return FULL^vs[0]
 if op=='a':return vs[0]&vs[1] if vs else FULL
 return vs[0]|vs[1] if len(vs)==2 else vs[0] if vs else 0
def evaluate(g,o,force=None):
 a=IN[:]
 for i,(op,args) in enumerate(g,N):
  a.append(force[1] if force and force[0]==i else val(op,[a[j] for j in args]))
 return a if force is None else a[o]
def compact(g,o,cut=None,e=None):
 vals=IN[:];out=[];seen={a:i for i,a in enumerate(vals)};memo={i:i for i in range(N)}
 def add(op,aa):
  z=val(op,[vals[i] for i in aa])
  if z in seen:return seen[z]
  r=len(vals);vals.append(z);out.append((op,tuple(aa)));seen[z]=r;return r
 def expr(x):
  if isinstance(x,int):return visit(x)
  return add(x[0],[expr(t) for t in x[1:]])
 def visit(i):
  if i in memo:return memo[i]
  if i==cut:z=expr(e)
  else:
   op,aa=g[i-N];z=add(op,[visit(j) for j in aa])
  memo[i]=z;return z
 y=visit(o)
 # semantic reuse can leave dead temporary nodes; remove them.
 reachable=set()
 def mark(i):
  if i<N or i in reachable:return
  reachable.add(i)
  for j in out[i-N][1]:mark(j)
 mark(y);rem={i:i for i in range(N)};gg=[]
 for i,(op,aa) in enumerate(out,N):
  if i in reachable:rem[i]=N+len(gg);gg.append((op,tuple(rem[j] for j in aa)))
 return gg,rem[y]
def cones(g):
 c=[0]*N
 for i,(_,aa) in enumerate(g):c.append(1<<i)
 for i,(_,aa) in enumerate(g,N):
  for a in aa:c[i]|=c[a]
 return c
def outside(g,o,cut):
 seen=set();stack=[o]
 while stack:
  i=stack.pop()
  if i<N or i==cut or i in seen:continue
  seen.add(i);stack.extend(g[i-N][1])
 return sum(1<<(i-N) for i in seen)
def rewrite(g,o,rng,ceiling):
 v=evaluate(g,o);c=cones(g)
 order=list(range(N,N+len(g)));rng.shuffle(order)
 candidates=[]
 for i in order[:min(4,len(order))]:
  care=evaluate(g,o,(i,0))^evaluate(g,o,(i,FULL));wanted=v[i]&care
  fixed=outside(g,o,i);av=[j for j in range(len(v)) if not c[j]>>(i-N)&1]
  masked={j:v[j]&care for j in av};expr=[]
  for a in av:
   if masked[a]==wanted:expr.append((a,c[a]))
   if (care^masked[a])==wanted:expr.append((('n',a),c[a]|(1<<63)))
  for a,b in itertools.combinations(av,2):
   x,y=masked[a],masked[b]
   if x&y==wanted:expr.append((('a',a,b),c[a]|c[b]|(1<<63)))
   if x|y==wanted:expr.append((('o',a,b),c[a]|c[b]|(1<<63)))
  # Explore two-level substitutions with a first arbitrary pair or NOT,
  # then one further binary operation or NOT. Bound to a random sample.
  if rng.random()<.45:
   pairs=list(itertools.combinations(av,2));rng.shuffle(pairs)
   for a,b in pairs[:60]:
    for op,z in [('a',masked[a]&masked[b]),('o',masked[a]|masked[b])]:
     root=(op,a,b);cost=c[a]|c[b]|(1<<63)
     if (care^z)==wanted:expr.append((('n',root),cost|(1<<62)))
     for d in av:
      if z&masked[d]==wanted:expr.append((('a',root,d),cost|c[d]|(1<<62)))
      if z|masked[d]==wanted:expr.append((('o',root,d),cost|c[d]|(1<<62)))
  rng.shuffle(expr)
  expr.sort(key=lambda q:(q[1]|fixed).bit_count())
  for e,cost in expr[:25]:
   if (cost|fixed).bit_count()>ceiling+2:continue
   gg,oo=compact(g,o,i,e)
   if len(gg)<=ceiling and sum(op=="n" for op,_ in gg)<=1 and (gg,oo)!=(g,o):
    assert evaluate(gg,oo)[oo]==v[o]
    candidates.append((gg,oo))
  if candidates and min(len(x[0]) for x in candidates)<len(g):break
 if not candidates:return None
 candidates.sort(key=lambda q:len(q[0]))
 return rng.choice(candidates[:min(8,len(candidates))])
def fromp(w):
 return compact([({'and':'a','or':'o','not':'n'}[op],tuple(aa)) for op,aa in w[0]],w[1])
def top(g,o,t):
 w=([({'a':'and','o':'or','n':'not'}[op],list(aa)) for op,aa in g],o)
 assert p.valid(('matrix',6,6,len(g),t,'FanInTwo'),w)
 return w
def seeds(t,rng,initial):
 problem=('matrix',6,6,100,t,'FanInTwo')
 arr=[initial]
 for dual in (False,True):
  q=FULL^t if dual else t
  for tr in (False,True):
   ee=[p.grouped(6,6,q,tr),p.matrix_shared(6,6,q,tr,False),p.matrix_shared(6,6,q,tr,True)]
   ee.extend(p.rect_expr(6,6,q,rng,tr) for _ in range(25))
   for e in ee:
    if dual:e=('not',e)
    w=p.compact(problem,*p.compile_expr(N,e))
    if w:arr.append(w)
 x=[]
 for w in arr:
  g,o=fromp(w);assert evaluate(g,o)[o]==t
  x.append((g,o))
 x.sort(key=lambda q:len(q[0]))
 return x[:25]
def main():
 t=int(sys.argv[1]);secs=float(sys.argv[2]);rng=random.Random(t)
 d=json.load(open('accepted-upper.json'));w=d['witness']
 pool=[q for q in seeds(t,rng,w) if sum(op=="n" for op,_ in q[0])<=1];best=pool[0];cur=best;start=time.monotonic();trials=0;seen=set();hits=0
 def save():
  w=top(*best,t);Path('rewrite-'+str(t)+'.json').write_text(json.dumps(dict(table=t,size=len(best[0]),witness=w,trials=trials,hits=hits),indent=2)+'\n')
 save();print('initial',len(best[0]),flush=True)
 while time.monotonic()-start<secs:
  trials+=1
  # Allow neutral and +1 moves; periodically restart from diverse seeds.
  if trials%80==0:cur=rng.choice(pool)
  limit=min(len(best[0])+2,len(cur[0])+(1 if rng.random()<.2 else 0))
  q=rewrite(*cur,rng,limit)
  if q is None:cur=rng.choice(pool);continue
  key=tuple(q[0]),q[1]
  if key in seen:cur=rng.choice(pool);continue
  seen.add(key);cur=q;hits+=1
  if len(q[0])<len(best[0]):
   best=q;pool.insert(0,q);pool=pool[:25];save();print('improved',len(q[0]),'trials',trials,flush=True)
  elif len(q[0])==len(best[0]) and rng.random()<.1:pool.append(q);pool=pool[-25:]
  if len(best[0])<=13:break
  if trials%300==0:print('progress',trials,'hits',hits,'best',len(best[0]),'elapsed',round(time.monotonic()-start),flush=True)
 save();print('FINAL',len(best[0]),trials,hits,flush=True)
if __name__=='__main__':main()
