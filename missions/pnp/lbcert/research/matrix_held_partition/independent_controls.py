"""Cross-check new searches against independent small forward enumeration."""
import json,random,itertools,subprocess
from pathlib import Path
def ins(n,m):
 return [sum(1<<(i*m+j) for i in range(n) for j in range(m) if (i==x if x<n else j==x-n)) for x in range(n+m)]
def forward(n,m,k):
 states={frozenset(ins(n,m))};out=[]
 for b in range(k+1):
  out.append(set().union(*states))
  if b==k:break
  nxt=set(states)
  for s in states:
   for a,c in itertools.combinations(s,2):
    for x in (a&c,a|c):
     if x not in s:nxt.add(s|{x})
  states=nxt
 return out
def run(exe,n,m,k,t):
 q=subprocess.run(['./'+exe],input=f'{n} {m} {k} 1000000 {t}\n',capture_output=True,text=True,check=True,timeout=15)
 a=q.stdout.splitlines();status=a[0].split()[0]
 if status=='found':
  v=ins(n,m)
  for l in a[1:]:
   op,x,y,z=map(int,l.split());assert x in v and y in v and z==(x|y if op else x&y);v.append(z)
  assert len(a)-1<=k and t in v
 return status
if __name__=='__main__':
 r=random.Random(9091);out=[]
 for n,m,kmax in ((2,2,4),(2,3,3),(3,3,3)):
  ts=list(range(1,(1<<(n*m))-1))
  if n==m==3:ts=r.sample(ts,40)
  fs=forward(n,m,kmax);count=0
  for t in ts:
   for k in range(kmax+1):
    expect='found' if t in fs[k] else 'none'
    for e in ('pattern','tree_prune','tree_partition'):
     assert run(e,n,m,k,t)==expect,(e,n,m,k,t)
     count+=1
  out.append(dict(n=n,m=m,kmax=kmax,comparisons=count));print(out[-1],flush=True)
 Path('independent-controls.json').write_text(json.dumps(out,indent=2)+'\n')
 print('passed',sum(x['comparisons'] for x in out),flush=True)
