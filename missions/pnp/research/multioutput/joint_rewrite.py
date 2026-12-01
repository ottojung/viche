"""Multioutput observability-don't-care rewrites.
An output-specific care mask is projected back through each cut, then
unioned. Every accepted change is independently replayed on all rows.
"""
import argparse,collections,itertools,json,math,random,time
from pathlib import Path
import cover_parity as cp
FULL=cp.FULL
N=len(cp.INP)

def action(op,a,b):
 return a&b if op==0 else a|b if op==1 else FULL^a

def evals(g,force=None):
 v=list(cp.INP)
 for i,(op,a,b) in enumerate(g,N):
  v.append(force[1] if force and i==force[0] else action(op,v[a],v[b]))
 return v

def cones(g):
 c=[0]*N
 for i,(op,a,b) in enumerate(g):
  c.append(c[a]|(c[b] if op!=2 else 0)|(1<<i))
 return c

def fixed(g,outs,cut):
 s=0;todo=list(outs)
 while todo:
  i=todo.pop()
  if i<N or i==cut or s>>(i-N)&1:continue
  s|=1<<(i-N);op,a,b=g[i-N];todo.append(a)
  if op!=2:todo.append(b)
 return s

def rebuild(g,outs,cut=None,expr=None):
 out=[];v=list(cp.INP);by={x:i for i,x in enumerate(v)};memo={i:i for i in range(N)}
 def add(op,a,b):
  z=action(op,v[a],v[b])
  if z in by:return by[z]
  i=len(v);v.append(z);by[z]=i;out.append((op,a,b if op!=2 else a));return i
 def ex(e):
  if isinstance(e,int):return visit(e)
  op,a,b=e;aa=ex(a);bb=aa if op==2 else ex(b);return add(op,aa,bb)
 def visit(i):
  if i in memo:return memo[i]
  if i==cut:j=ex(expr)
  else:
   op,a,b=g[i-N];a=visit(a);b=a if op==2 else visit(b);j=add(op,a,b)
  memo[i]=j;return j
 o=tuple(visit(i) for i in outs)
 c=cones(out);s=0
 for i in o:s|=c[i]
 ids={i:i for i in range(N)};r=[]
 for i in cp.bits(s):
  op,a,b=out[i];ids[N+i]=N+len(r);r.append((op,ids[a],ids[b]))
 return r,tuple(ids[i] for i in o)

def alternatives(g,outs,care,cut,rng,budget,two=True):
 v=evals(g);c=cones(g);z=evals(g,(cut,0));u=evals(g,(cut,FULL))
 cm=(z[outs[0]]^u[outs[0]])|((z[outs[1]]^u[outs[1]]|z[outs[2]]^u[outs[2]])&care)
 want=v[cut]&cm;f=fixed(g,outs,cut)
 avail=[(i,t&cm,c[i]|f) for i,t in enumerate(v) if not c[i]>>(cut-N)&1]
 rng.shuffle(avail);ans=[];pairs=[]
 def offer(mask,e,cost):
  if mask==want and cost<=budget:ans.append((cost,rng.random(),e))
 for i,a,ac in avail:
  offer(a,i,ac.bit_count());offer(cm^a,(2,i,i),ac.bit_count()+1)
 for j,(i,a,ac) in enumerate(avail):
  for k,b,bc in avail[j+1:]:
   d=ac|bc;cc=d.bit_count()+1
   if cc>budget:continue
   for op,t in ((0,a&b),(1,a|b)):
    e=(op,i,k);offer(t,e,cc)
    offer(cm^t,(2,e,e),cc+1)
    if two and cc<budget:pairs.append((t,d,e))
 if two:
  # Need only two-gate candidates within cone union budget.
  for t,d,e in pairs:
   for i,a,ac in avail:
    cc=(d|ac).bit_count()+2
    if cc>budget:continue
    offer(t&a,(0,e,i),cc);offer(t|a,(1,e,i),cc)
 ans.sort(key=lambda x:(x[0],x[1]))
 return [e for _,_,e in ans[:30]]

def run(mask,marks,g,outs,k,seconds,seed,out):
 rng=random.Random(seed);care=cp.truth(mask);g,outs=rebuild(g,outs);assert cp.replay(mask,marks,g,*outs)
 best=(g,outs);end=time.monotonic()+seconds;seen=set();pool=[best];trials=0;moves=collections.Counter()
 while time.monotonic()<end:
  g,outs=rng.choice(pool);cuts=list(range(N,N+len(g)));rng.shuffle(cuts);improved=False
  for cut in cuts:
   if time.monotonic()>=end:break
   budget=len(best[0])+int(rng.random()<.15)
   alts=alternatives(g,outs,care,cut,rng,budget)
   for e in alts:
    h,o=rebuild(g,outs,cut,e);trials+=1
    if len(h)>budget:continue
    key=(tuple(h),o)
    if key in seen:continue
    seen.add(key)
    assert cp.replay(mask,marks,h,*o)
    moves[len(h)]+=1
    if len(h)<len(best[0]):
     best=(h,o);print('best',len(h),'trials',trials,flush=True)
     pool=[(h,o)];improved=True
    else:
     pool.append((h,o))
     if len(pool)>80:pool.pop(rng.randrange(1,len(pool)))
    if len(best[0])<=k:break
   if improved or len(best[0])<=k:break
  if len(best[0])<=k:break
  if trials%100==0:print('trials',trials,'pool',len(pool),'moves',dict(moves),flush=True)
  if len(seen)>100000:seen.clear()
 b,oo=best;out.write_text(json.dumps(dict(mask=mask,marks=marks,budget=k,trials=trials,moves=dict(moves),best=dict(cost=len(b),gates=b,output=oo[0],p=oo[1],q=oo[2])),indent=2)+'\n');print('final',len(b),trials,dict(moves),flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('out',type=Path);p.add_argument('--seconds',type=float,default=240);p.add_argument('--seed',type=int,default=871);a=p.parse_args();d=json.loads(a.input.read_text());w=d['best'];run(d['mask'],d['marks'],w['gates'],(w['output'],w['p'],w['q']),d['budget'],a.seconds,a.seed,a.out)
