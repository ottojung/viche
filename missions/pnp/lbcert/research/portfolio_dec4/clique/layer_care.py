"""Exact monotone layer-7 classifier via CNF cover and DNF factoring."""
import json,random,itertools as it,time,collections
from pathlib import Path
N=15;F=(1<<N)-1;T=int(Path('table.hex').read_text(),16)
P=[i for i in range(1<<N) if i.bit_count()==7 and T>>i&1]
Q=[i for i in range(1<<N) if i.bit_count()==7 and not T>>i&1]
assert len(P)==135 and len(Q)==6300
# Clause hits all positives; negative rows it excludes.
C=[]
for s in sorted(range(1,1<<N),key=int.bit_count):
 if s.bit_count()>8:break
 if any((s&t)==t for t,m in C):continue
 if not all(s&t for t in P):continue
 m=sum(1<<i for i,t in enumerate(Q) if not s&t)
 if m:C.append((s,m))
D=[]
for s in sorted(range(1,1<<N),key=int.bit_count):
 if s.bit_count()>7:break
 if any((s&t)==t for t,m in D):continue
 if any(s&t==s for t in Q):continue
 m=sum(1<<i for i,t in enumerate(P) if s&t==s)
 if m:D.append((s,m))
print('minimal useful clauses',len(C),collections.Counter(s.bit_count() for s,m in C),flush=True)
print('minimal useful terms',len(D),collections.Counter(s.bit_count() for s,m in D),flush=True)
def cover(C,n,mode,seed):
 r=random.Random(seed);u=(1<<n)-1;chosen=[]
 while u:
  s,m=max(C,key=lambda q:((q[1]&u).bit_count()/(q[0].bit_count()**mode))*(.8+.4*r.random()))
  if not m&u:raise RuntimeError('no cover')
  chosen.append((s,m));u&=~m
 r.shuffle(chosen)
 for i in range(len(chosen)-1,-1,-1):
  u=0
  for j,(s,m) in enumerate(chosen):
   if i!=j:u|=m
  if u==(1<<n)-1:chosen.pop(i)
 return [s for s,m in chosen]
best={}
for C0,n,typ in [(C,len(Q),'CNF'),(D,len(P),'DNF')]:
 for i in range(150):
  z=cover(C0,n,[0,.5,1,1.5][i%4],i)
  cost=sum(s.bit_count() for s in z)-1
  if typ not in best or cost<best[typ]['cost']:
   best[typ]=dict(cost=cost,masks=z)
   print(typ,'cost',cost,'terms',len(z),flush=True)
Path('layer-cover.json').write_text(json.dumps(best,indent=2)+'\n')
# Use existing factor search with arbitrary clause masks, dualize the CNF.
s=Path('factor_threshold.py').read_text().split('rng=random.Random(347)')[0]
exec(s)
rng=random.Random(563);best_size=132;start=time.monotonic();n=0
while time.monotonic()-start<120:
 typ=rng.choice(['CNF','DNF']);kset=best[typ]['masks']
 d=Dag()
 # Factor with the same syntactic algorithm, dual ops for CNF.
 oldadd=d.add
 if typ=='CNF':d.add=lambda op,a,b:oldadd('or' if op=='and' else 'and',a,b)
 # fact() validates K4, so use its unvalidated core.
 ns={}
 exec(s[s.index('def fact('):s.index('# Shared order-statistic')].replace('k=f(tuple(sorted(K)));assert d.w[k]==KT','k=f(tuple(sorted(kset)))'),globals(),ns)
 k=ns['fact'](d,rng,rng.choice([1,3,10,20]))
 d.add=oldadd
 assert all(d.w[k]>>i&1 for i in P) and not any(d.w[k]>>i&1 for i in Q)
 arr=list(range(N))+[k];rng.shuffle(arr)
 o=network(d,arr)
 g,o=d.compact(o);n+=1
 if len(g)<best_size:
  best_size=len(g);Path('layer-best.json').write_text(json.dumps(dict(size=best_size,gates=g,out=o,kind=typ),indent=2)+'\n');print('BEST',best_size,typ,n,flush=True)
 if best_size<=100:break
print('FINAL',best_size,'trials',n,flush=True)
