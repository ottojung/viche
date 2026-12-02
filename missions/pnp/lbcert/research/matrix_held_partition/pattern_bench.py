import json,subprocess,resource,time,concurrent.futures
from pathlib import Path
def run(exe,n,m,k,t,cap=3000000,seconds=120):
 st=time.monotonic();u=resource.getrusage(resource.RUSAGE_CHILDREN)
 try:q=subprocess.run(['./'+exe],input=f'{n} {m} {k} {cap} {t}\n',capture_output=True,text=True,check=True,timeout=seconds)
 except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-st)
 ls=q.stdout.splitlines();a=ls[0].split();r=dict(status=a[0],nodes=int(a[1]),hits=int(a[2]),starts=int(a[3]),seconds=time.monotonic()-st,cpu=resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime-u.ru_utime)
 if a[0]=='found':
  v=[sum(1<<(i*m+j) for i in range(n) for j in range(m) if (i==x if x<n else j==x-n)) for x in range(n+m)]
  for line in ls[1:]:
   o,x,y,z=map(int,line.split());assert x in v and y in v and z==(x|y if o else x&y);v.append(z)
  assert t in v and len(ls)-1<=k
 return r
if __name__=='__main__':
 rows=[(4,5,11,975436),(5,5,12,32334380),(4,4,10,13740),(4,4,10,14302),(6,6,14,14496339471),(6,6,15,5206649796),(6,6,16,16899229195)]
 out=[]
 for n,m,k,t in rows:
  old=run('mono_critical',n,m,k,t,seconds=90)
  new=run('pattern',n,m,k,t,seconds=90)
  if old['status'] in ('none','found') and new['status'] in ('none','found'):assert old['status']==new['status']
  r=dict(n=n,m=m,k=k,t=t,old=old,new=new);out.append(r);print(r,flush=True)
  Path('pattern-results.json').write_text(json.dumps(out,indent=2)+'\n')
