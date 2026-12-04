"""Observability-care resynthesis for a 14-input graph, with exact replay.
Boundary-only masks are used only when all gates are monotone. Paid-NOT
moves are tested on all 16384 assignments; never trust boundary for them.
"""
from graph_control import *
import random,time,sys
from collections import Counter
from functools import lru_cache
def val(op,a,b=0,full=F):
 return a&b if op=='a' else a|b if op=='o' else full^a
def model(g,o,base,full,force=None):
 w=base[:]
 for i,(op,args) in enumerate(g,N):
  w.append(force[1] if force and force[0]==i else val(op,w[args[0]],w[args[1]] if len(args)==2 else 0,full))
 return w if force is None else w[o]
def compact(g,o,base,full,cut=None,repl=None):
 w=base[:];out=[];idx={v:i for i,v in enumerate(w)};memo={i:i for i in range(N)}
 def intern(op,args):
  z=val(op,w[args[0]],w[args[1]] if len(args)==2 else 0,full)
  if z in idx:return idx[z]
  j=len(w);w.append(z);idx[z]=j;out.append((op,tuple(args)));return j
 def expr(e):
  if isinstance(e,int):return visit(e)
  return intern(e[0],[expr(a) for a in e[1:]])
 def visit(i):
  if i not in memo:
   if i==cut:z=expr(repl)
   else:op,args=g[i-N];z=intern(op,[visit(a) for a in args])
   memo[i]=z
  return memo[i]
 root=visit(o)
 live=set();stack=[root]
 while stack:
  i=stack.pop()
  if i<N or i in live:continue
  live.add(i);stack.extend(out[i-N][1])
 rem={i:i for i in range(N)};gg=[]
 for i,(op,aa) in enumerate(out,N):
  if i in live:rem[i]=N+len(gg);gg.append((op,tuple(rem[a] for a in aa)))
 return gg,rem[root]
def cones(g):
 c=[0]*N
 for i,(op,aa) in enumerate(g,N):
  z=1<<(i-N)
  for a in aa:z|=c[a]
  c.append(z)
 return c
def outside(g,o,j):
 seen=set();todo=[o]
 while todo:
  i=todo.pop()
  if i<N or i==j or i in seen:continue
  seen.add(i);todo.extend(g[i-N][1])
 return sum(1<<(i-N) for i in seen)
def candidates(g,o,rng,base,full,allow,ceiling):
 w=model(g,o,base,full);c=cones(g)
 order=list(range(N,N+len(g)));rng.shuffle(order)
 for i in order[:min(6,len(order))]:
  care=model(g,o,base,full,(i,0))^model(g,o,base,full,(i,full))
  goal=w[i]&care;fixed=outside(g,o,i)
  av=[j for j in range(len(w)) if not c[j]>>(i-N)&1]
  # Pareto-ish shortlist per observed value. Masks count union of live cones;
  # distinct new operations have an additive count and are then compacted.
  bucket={}
  def add(z,expr,mask,cost):
   score=(mask|fixed).bit_count()+cost
   if score>ceiling+2:return
   q=bucket.setdefault(z,[])
   if len(q)>=3 and score>q[-1][0]:return
   q.append((score,mask,cost,expr));q.sort(key=lambda r:r[0]);del q[3:]
  for j in av:
   add(w[j]&care,j,c[j],0)
   if allow:add((full^w[j])&care,('n',j),c[j],1)
  for a,b in itertools.combinations(av,2):
   x=w[a]&care;y=w[b]&care;mask=c[a]|c[b]
   add(x&y,('a',a,b),mask,1);add(x|y,('o',a,b),mask,1)
  res=bucket.get(goal,[])[:]
  # Generate two-level and three-gate expressions by combining two
  # observed signals, exploiting AND/OR containment to restrict pairs.
  for op in ('a','o'):
   items=[]
   for z,rs in bucket.items():
    if (z&goal==goal if op=='a' else z&~goal==0):items.append((z,rs))
   rng.shuffle(items)
   items.sort(key=lambda r:r[1][0][0])
   # Search all for small lists; cap huge root lists by cost and randomness.
   items=items[:150]
   for k,(z,rs) in enumerate(items):
    for y,ss in items[k+1:]:
     if val(op,z,y,care)!=goal:continue
     for _,cm,nm,em in rs[:2]:
      for _,cn,nn,en in ss[:2]:
       score=(fixed|cm|cn).bit_count()+nm+nn+1
       if score<=ceiling+1:res.append((score,cm|cn,nm+nn+1,(op,em,en)))
  if allow:
   for q in bucket.get(care^goal,[])[:3]:
    score,cm,nm,em=q
    res.append((score+1,cm,nm+1,('n',em)))
  rng.shuffle(res);res.sort(key=lambda x:x[0])
  for _,__,___,expr in res[:22]:
   gg,oo=compact(g,o,base,full,i,expr)
   if len(gg)<=ceiling and (gg,oo)!=(g,o):
    assert model(gg,oo,base,full)[oo]==w[o]
    yield gg,oo
def main():
 secs=float(sys.argv[1]);allow=bool(int(sys.argv[2]));rng=random.Random(8791+allow)
 ctrl=json.load(open('graph-controls.json'));rows=ctrl['min_true']+ctrl['max_false']
 base=IN if allow else [sum((r>>i&1)<<j for j,r in enumerate(rows)) for i in range(N)]
 full=F if allow else (1<<len(rows))-1
 seeds=[compact(*ctrl["witness"],base,full)]
 for _ in range(70):
  order=[i for i in range(N) if rng.choice(ctrl["covers"])>>i&1] if False else list(range(N));rng.shuffle(order)
  g,o=star(order)
  if len(g)<=30:seeds.append(compact(g,o,base,full))
 seeds.sort(key=lambda q:len(q[0]));best=seeds[0];pool=seeds[:30];cur=best
 st=time.monotonic();trials=0;hits=0;seen=set();last=0
 def save():
  g,o=best;assert replay(g,o)
  Path(f'rewrite-{int(allow)}.json').write_text(json.dumps(dict(size=len(g),nots=sum(op=='n' for op,_ in g),witness=best,trials=trials,hits=hits,seconds=time.monotonic()-st),indent=2)+'\n')
 save()
 while time.monotonic()-st<secs:
  trials+=1
  if trials%15==0:cur=rng.choice(pool)
  ceiling=min(len(best[0])+2,len(cur[0])+int(rng.random()<.25))
  q=list(candidates(*cur,rng,base,full,allow,ceiling))
  if q:
   q.sort(key=lambda r:len(r[0]));cur=rng.choice(q[:min(8,len(q))])
   key=tuple(cur[0]),cur[1]
   if key in seen:cur=rng.choice(pool);continue
   seen.add(key);hits+=1
   if len(cur[0])<len(best[0]):
    best=cur;pool.insert(0,best);save();print('improved',len(best[0]),trials,flush=True)
    if len(best[0])<=18:break
   elif len(cur[0])==len(best[0]) and rng.random()<.15:pool.append(cur);pool=pool[-40:]
  else:cur=rng.choice(pool)
  if time.monotonic()-last>15:last=time.monotonic();print('progress',trials,hits,len(best[0]),round(last-st,1),flush=True)
 save();print('FINAL',len(best[0]),trials,hits,flush=True)
if __name__=='__main__':main()
