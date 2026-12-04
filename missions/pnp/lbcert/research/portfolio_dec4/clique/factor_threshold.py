import json, random, time, itertools as it
from pathlib import Path
from functools import lru_cache
N=15; M=1<<N; F=(1<<M)-1
IN=[sum(((1<<(1<<i))-1)<<(j+(1<<i)) for j in range(0,M,2<<i)) for i in range(N)]
T=int(Path('table.hex').read_text(),16);K=json.load(open('cores.json'))
KT=sum(1<<i for i in range(M) if any(i&c==c for c in K))
class Dag:
 def __init__(self):self.w=IN[:];self.g=[];self.ix={x:i for i,x in enumerate(IN)}
 def add(self,op,a,b):
  if a==b:return a
  v=self.w[a]&self.w[b] if op=='and' else self.w[a]|self.w[b]
  if v in self.ix:return self.ix[v]
  i=len(self.w);self.ix[v]=i;self.w.append(v);self.g.append((op,a,b));return i
 def fold(self,op,aa):
  aa=list(aa)
  while len(aa)>1:
   aa=[self.add(op,aa[i],aa[i+1]) if i+1<len(aa) else aa[i] for i in range(0,len(aa),2)]
  return aa[0]
 def compact(self,o,target=T):
  assert self.w[o]==target
  seen=set();q=[o]
  while q:
   i=q.pop()
   if i<N or i in seen:continue
   seen.add(i);q.extend(self.g[i-N][1:])
  mp={i:i for i in range(N)};g=[]
  for i,(op,a,b) in enumerate(self.g,N):
   if i in seen:mp[i]=N+len(g);g.append((op,mp[a],mp[b]))
  w=IN[:]
  for op,a,b in g:w.append(w[a]&w[b] if op=='and' else w[a]|w[b])
  assert w[mp[o]]==target
  return g,mp[o]
def fact(d,rng,mode):
 @lru_cache(None)
 def f(terms):
  if len(terms)==1:
   aa=[i for i in range(N) if terms[0]>>i&1];rng.shuffle(aa)
   return d.fold('and',aa)
  common=terms[0]
  for t in terms:common&=t
  if common:
   a=f((common,));b=f(tuple(sorted(t^common for t in terms)))
   return d.add('and',a,b)
  # candidate factored subset with >=2 terms, evaluate simple savings.
  cand=set()
  for a,b in it.combinations(terms,2):
   z=a&b
   if z:
    cand.add(z)
    cand.update(1<<i for i in range(N) if z>>i&1)
  if not cand:return d.fold('or',[f((t,)) for t in terms])
  def score(z):
   c=sum(t&z==z for t in terms);sz=z.bit_count()
   return (c-1)*sz + rng.random()*mode
  z=max(cand,key=score)
  yes=tuple(t^z for t in terms if t&z==z)
  no=tuple(t for t in terms if t&z!=z)
  v=d.add('and',f((z,)),f(tuple(sorted(yes))))
  return d.add('or',v,f(no)) if no else v
 k=f(tuple(sorted(K)));assert d.w[k]==KT
 return k
# Shared order-statistic threshold dynamic programming on a binary partition.
def threshold(d,arr,k,shape):
 @lru_cache(None)
 def th(a,k):
  if k==1:return d.fold('or',a)
  if k==len(a):return d.fold('and',a)
  j=len(a)//2 if shape==0 else (len(a)+1)//2 if shape==1 else max(1,len(a)//3)
  l,r=a[:j],a[j:];z=[]
  for i in range(max(0,k-len(r)),min(k,len(l))+1):
   if i==0:z.append(th(r,k))
   elif i==k:z.append(th(l,k))
   else:z.append(d.add('and',th(l,i),th(r,k-i)))
  return d.fold('or',z)
 return th(tuple(arr),k)
layers=[[(0,1),(2,3),(4,5),(6,7),(8,9),(10,11),(12,13),(14,15)],[(0,6),(2,4),(9,15),(11,13)],[(4,9),(6,11)],[(1,9),(3,11),(4,12),(6,14)],[(0,4),(1,10),(2,6),(3,8),(5,14),(7,12),(9,13),(11,15)],[(1,12),(3,14),(4,7),(5,6),(8,11),(9,10)],[(1,3),(4,5),(6,7),(8,9),(10,11),(12,14)],[(3,5),(6,8),(7,9),(10,12)],[(5,8),(7,10)],[(5,7),(8,10)]]
def network(d,arr):
 for layer in layers:
  for a,b in layer:
   x,y=arr[a],arr[b];arr[a]=d.add('and',x,y);arr[b]=d.add('or',x,y)
 return d.add('or',arr[7],arr[8])
rng=random.Random(347);best=145;start=time.monotonic();trials=0
while time.monotonic()-start<180:
 d=Dag();k=fact(d,rng,rng.choice([1,3,10,20]))
 kg,ko=d.compact(k,KT)
 arr=list(range(N))+[k];rng.shuffle(arr)
 mode=rng.randrange(4);o=network(d,arr) if mode==3 else threshold(d,arr,8,mode)
 g,o=d.compact(o);trials+=1
 if len(g)<best:
  best=len(g);Path('factor-best.json').write_text(json.dumps(dict(size=best,gates=g,out=o,clique_size=len(kg),mode=mode),indent=2)+'\n');print('BEST',best,'K4',len(kg),'mode',mode,'trial',trials,flush=True)
 if best<=100:break
print('FINAL',best,'trials',trials,flush=True)
