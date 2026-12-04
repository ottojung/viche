"""Bounded alternate rectangular restrictions for the last K13 support."""
from rectangular import cores,screen
from pathlib import Path
import json,time
T=5739452190;S=2047;K=13
C=[]
for n,m,rr,cc,t,mask,ids in cores(T,6,6,[(3,6),(6,3),(4,6),(6,4),(5,6),(6,5)]):
 k=K-(S&~mask).bit_count();a=sum(1<<i for i,j in enumerate(ids) if S>>j&1)
 C.append((n*m,k,a.bit_count(),n,m,t,a,rr,cc))
C.sort();out=[];seen=set();st=time.monotonic()
for _,k,_,n,m,t,a,rr,cc in C:
 if time.monotonic()-st>120:break
 q=n,m,t,k,a
 if q in seen:continue
 seen.add(q);r=screen(t,n,m,k,a,secs=5,cap=300000)
 row=dict(n=n,m=m,t=t,k=k,allowed=a,rows=rr,cols=cc,**r);out.append(row)
 Path('alternate-cores.json').write_text(json.dumps(out,indent=2)+'\n')
 if r['status']=='none':
  print('EXCLUDED',row,flush=True);break
 if len(out)%10==0:print(len(out),r['status'],round(time.monotonic()-st,1),flush=True)
print('FINAL',len(out),sum(r['status']=='none' for r in out),flush=True)
