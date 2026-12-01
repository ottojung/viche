"""Independent forward enumeration of small monotone one-hot matrices."""
import itertools,random,subprocess,json
from pathlib import Path
def inputs(n,m):
 return [sum(1<<(i*m+j) for i in range(n) for j in range(m) if (i==a if a<n else j==a-n)) for a in range(n+m)]
def forward(n,m,k):
 st={frozenset(inputs(n,m))};out=[]
 for b in range(k+1):
  out.append(set().union(*st))
  if b==k:break
  nxt=set(st)
  for s in st:
   for a,c in itertools.combinations(s,2):
    for x in (a&c,a|c):
     if x not in s:nxt.add(s|{x})
  st=nxt
 return out
def run(exe,n,m,t,k):
 p=subprocess.run(['./'+exe],input=f'{n} {m} {k} 1000000 {t}\n',capture_output=True,text=True,check=True,timeout=20)
 a=p.stdout.splitlines();s=a[0].split()[0]
 if s=='found':
  v=inputs(n,m);g=[]
  for l in a[1:]:
   op,x,y,z=map(int,l.split());assert x in v and y in v and z==(x|y if op else x&y)
   g.append((op,v.index(x),v.index(y)));v.append(z)
  assert len(g)<=k and t in v
  o=v.index(t)
  for i in range(n):
   for j in range(m):
    w=[int(x==i) for x in range(n)]+[int(y==j) for y in range(m)]
    for op,x,y in g:w.append(w[x]|w[y] if op else w[x]&w[y])
    assert w[o]==t>>(i*m+j)&1
 return s
if __name__=='__main__':
 rng=random.Random(774);out=[]
 for n,m,kmax in [(2,2,4),(2,3,3),(3,3,3)]:
  reach=forward(n,m,kmax);ts=list(range(1,(1<<(n*m))-1))
  if n==m==3:ts=rng.sample(ts,40)
  count=0
  for t in ts:
   for k in range(kmax+1):
    expect='found' if t in reach[k] else 'none'
    for exe in ('mono','mono_critical'):
     s=run(exe,n,m,t,k);assert s==expect,(exe,n,m,t,k,s,expect)
     count+=1
  out.append(dict(n=n,m=m,k=kmax,comparisons=count));print(n,m,count,'passed',flush=True)
 Path('controls.json').write_text(json.dumps(out,indent=2)+'\n')
 print('all',sum(r['comparisons'] for r in out),flush=True)
