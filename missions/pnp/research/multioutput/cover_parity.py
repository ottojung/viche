"""Joint cover and promised-parity synthesis; computational witnesses only."""
import argparse,collections,itertools,json,math,random,time
from pathlib import Path
N=8;FULL=(1<<256)-1
INP=[sum(1<<x for x in range(256) if x>>i&1) for i in range(8)]+[0,FULL]

def bits(x):
 while x:
  b=x&-x;yield b.bit_length()-1;x^=b

def graph(mask):
 return [(i,j) for j in range(N) for i in range(j) if mask>>(j*(j-1)//2+i)&1]

def truth(mask):
 return FULL^sum(1<<x for x in range(256) if any(not(x>>a&1 or x>>b&1) for a,b in graph(mask)))

def replay(mask,marks,g,o,p,q):
 v=list(INP)
 for op,a,b in g:
  assert op in (0,1,2) and 0<=a<len(v) and 0<=b<len(v)
  v.append(v[a]&v[b] if op==0 else v[a]|v[b] if op==1 else FULL^v[a])
 care=truth(mask);a,b,c=marks
 return v[o]==care and (v[p]^INP[a]^INP[b])&care==0 and (v[q]^INP[b]^INP[c])&care==0

def rectangles(mask):
 es=graph(mask);eid={e:i for i,e in enumerate(es)}
 adj=[0]*N
 for a,b in es:adj[a]|=1<<b;adj[b]|=1<<a
 r=[]
 for a in range(1,1<<N):
  common=(1<<N)-1
  for i in bits(a):common&=adj[i]
  b=common
  while b:
   if a<b:
    e=sum(1<<eid[tuple(sorted((i,j)))] for i in bits(a) for j in bits(b))
    r.append((a,b,e))
   b=(b-1)&common
 return r

def plan(rects,ne,rng):
 rem=(1<<ne)-1;selected=[];masks=set()
 while rem:
  def score(r):
   a,b,e=r;gain=(rem&e).bit_count()
   if not gain:return -1
   cost=2
   for z in (a,b):
    cost+=min([z.bit_count()-1]+[(z^s).bit_count() for s in masks if z&s==s])
   return gain/cost**rng.uniform(.75,1.45)*math.exp(rng.uniform(-.55,.55))
  a,b,e=max(rects,key=score)
  selected.append((a,b));masks.update((a,b));rem&=~e
 return selected

def cover_build(rects,rng,dual=False):
 v=list(INP);g=[];cache={x:i for i,x in enumerate(v)}
 def add(op,a,b):
  t=v[a]&v[b] if op==0 else v[a]|v[b] if op==1 else FULL^v[a]
  if t in cache:return cache[t]
  j=len(v);cache[t]=j;v.append(t);g.append((op,a,b));return j
 def join(op,ls):
  a=ls[0]
  for b in ls[1:]:a=add(op,a,b)
  return a
 sets={a:set(bits(a)) for pair in rects for a in pair}
 while True:
  c=collections.Counter(ab for s in sets.values() for ab in itertools.combinations(sorted(s),2))
  opt=[(ab,z) for ab,z in c.items() if z>1]
  if not opt:break
  (a,b),_=max(opt,key=lambda x:x[1]+rng.random()*.9)
  z=add(0,a,b)
  for s in sets.values():
   if a in s and b in s:s.difference_update((a,b));s.add(z)
 wires={a:join(0,sorted(s)) for a,s in sets.items()}
 gates=[add(1,wires[a],wires[b]) for a,b in rects]
 o=join(0,gates)
 return g,o,v

def extra(v,care,marks,maxcost,rng):
 # Search on projected care masks; retain shortest producer for each new mask.
 # Both desired outputs may share a computed signal, and any existing cover
 # wire is free. Beam selection is heuristic, no negative claim.
 a,b,c=marks
 goals=((INP[a]^INP[b])&care,(INP[b]^INP[c])&care)
 vals=tuple(dict.fromkeys(x&care for x in v));ids={x&care:i for i,x in enumerate(v)}
 if all(t in ids for t in goals):return [],ids[goals[0]],ids[goals[1]]
 # enumerate one-step and recursively two-step, with cheap closeness ranking
 beam=[((),tuple(vals),ids)];seen=set()
 for depth in range(1,maxcost+1):
  nxt=[]
  for gs,vs,ix in beam:
   choices={}
   for i,x in enumerate(vs):
    options=[(2,x,x,care^x)]
    options.extend((op,x,y,z) for y in vs[i+1:] for op,z in ((0,x&y),(1,x|y)))
    for op,u,w,z in options:
     if z in ix or z in choices:continue
     choices[z]=(op,ix[u],ix[w])
   for z,g in choices.items():
    ng=gs+(g,);ni={**ix,z:len(v)+len(gs)}
    if all(t in ni for t in goals):return list(ng),ni[goals[0]],ni[goals[1]]
    if depth==maxcost:continue
    key=frozenset(ni)-frozenset(ids)
    if key in seen:continue
    seen.add(key)
    rank=0
    for t in goals:
     if t in ni:rank-=20
     else:rank+=min((t^x).bit_count() for x in ni)
    nxt.append((rank+rng.random()*.3,ng,vs+(z,),ni))
  nxt.sort(key=lambda x:x[0]);beam=[(g,v,i) for _,g,v,i in nxt[:72]]
  if not beam:break
 return None

def run(mask,marks,budget,seconds,out,seed):
 rng=random.Random(seed);rects=rectangles(mask);care=truth(mask);ne=len(graph(mask))
 print('mask',mask,'marks',marks,'rects',len(rects),'care',care.bit_count(),flush=True)
 end=time.monotonic()+seconds;best=None;seen=set();trials=0;stats=collections.Counter();coverbest=999
 while time.monotonic()<end:
  r=plan(rects,ne,rng);g,o,v=cover_build(r,rng)
  assert v[o]==care
  trials+=1;coverbest=min(coverbest,len(g));stats[len(g)]+=1
  key=tuple(sorted(x&care for x in v))
  if key in seen:continue
  seen.add(key)
  if len(g)>min(budget+5,(best['cost'] if best else 999)):continue
  maxcost=min(5,(best['cost']-len(g)-1 if best else 5))
  if maxcost<0:continue
  s=extra(v,care,marks,maxcost,rng)
  if s:
   more,p,q=s;gg=g+more
   assert replay(mask,marks,gg,o,p,q)
   if not best or len(gg)<best['cost']:
    best=dict(cost=len(gg),gates=gg,output=o,p=p,q=q,cover_gates=len(g),rectangles=r)
    print('best',best['cost'],'cover',len(g),'trials',trials,flush=True)
  out.write_text(json.dumps(dict(mask=mask,marks=marks,budget=budget,trials=trials,cover_best=coverbest,stats=dict(stats),best=best))+'\n')
  if best and best['cost']<=budget:break
 out.write_text(json.dumps(dict(mask=mask,marks=marks,budget=budget,trials=trials,cover_best=coverbest,stats=dict(stats),best=best))+'\n')
 print('final',trials,coverbest,best and best['cost'],flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mask',type=int);p.add_argument('marks',nargs=3,type=int);p.add_argument('budget',type=int);p.add_argument('out',type=Path);p.add_argument('--seconds',type=float,default=180);p.add_argument('--seed',type=int,default=271);a=p.parse_args();run(a.mask,a.marks,a.budget,a.seconds,a.out,a.seed)
