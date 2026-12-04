"""Independent forward enumeration retaining all wires (no live-state pruning)."""
import itertools,subprocess,collections,random
from pathlib import Path
D=Path(__file__).parent
def run(n,t,k,h,cap=1000000,seconds=5):
 r=subprocess.run([str(D/'paid-search')],input=f'{n} {k} {h} {cap} {t:x}\n',text=True,capture_output=True,timeout=seconds,check=True)
 a=r.stdout.splitlines();s,nodes,hits=a[0].split()
 out=dict(status=s,nodes=int(nodes),hits=int(hits))
 if s=='found':
  m={sum(1<<x for x in range(1<<n) if x>>i&1):i for i in range(n)};g=[];nn=bb=0
  for line in a[1:]:
   op,x,y,z=line.split();x,y,z=map(lambda x:int(x,16),(x,y,z))
   if op=='n':
    nn+=1;assert z==((1<<(1<<n))-1)^x
    g.append(('not',[m[x]]))
   else:
    bb+=1;assert z==(x&y if op=='a' else x|y)
    g.append(('and' if op=='a' else 'or',[m[x],m[y]]))
   m[z]=n+len(g)-1
  assert nn<=h and bb<=k
  o=m[t]
  for x in range(1<<n):
   v=[bool(x>>i&1) for i in range(n)]
   for op,a in g:v.append(not v[a[0]] if op=='not' else all(v[i] for i in a) if op=='and' else any(v[i] for i in a))
   assert v[o]==bool(t>>x&1)
  out['witness']=(g,o)
 return out
def forward(n,k,h):
 full=(1<<(1<<n))-1;inp=tuple(sorted(sum(1<<x for x in range(1<<n) if x>>i&1) for i in range(n)))
 layers={(0,0):{inp}}
 for i in range(k+1):
  for j in range(h+1):
   s=layers.get((i,j),())
   if i<k:
    dst=layers.setdefault((i+1,j),set())
    for a in s:
     for x,y in itertools.combinations(a,2):
      for v in (x&y,x|y):
       if v not in a:dst.add(tuple(sorted(a+(v,))))
   if j<h:
    dst=layers.setdefault((i,j+1),set())
    for a in s:
     for x in a:
      v=full^x
      if v not in a:dst.add(tuple(sorted(a+(v,))))
 return {w for ss in layers.values() for a in ss for w in a}
if __name__=='__main__':
 total=0
 for n,k,h in [(2,k,h) for k in range(4) for h in range(3)]+[(3,k,h) for k in range(4) for h in range(2)]:
  f=forward(n,k,h)
  for t in range(1,(1<<(1<<n))-1):
   r=run(n,t,k,h)
   assert r['status'] in ('found','none') and (r['status']=='found')==(t in f),(n,k,h,t,r,t in f)
   total+=1
  print('control',n,k,h,len(f),total,flush=True)
 print('passed',total,flush=True)
