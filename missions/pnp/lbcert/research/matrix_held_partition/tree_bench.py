import json,time,subprocess,resource
from pathlib import Path
def run(exe,n,m,k,t,cap=3000000,seconds=90):
 st=time.monotonic();u=resource.getrusage(resource.RUSAGE_CHILDREN)
 try:p=subprocess.run(['./'+exe],input=f'{n} {m} {k} {cap} {t}\n',capture_output=True,text=True,check=True,timeout=seconds)
 except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-st)
 a=p.stdout.splitlines()[0].split()
 return dict(status=a[0],nodes=int(a[1]),hits=int(a[2]),starts=int(a[3]),pruned=int(a[4]) if len(a)>4 else None,cpu=resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime-u.ru_utime,seconds=time.monotonic()-st)
out=[]
for n,m,k,t in [(4,5,11,975436),(5,5,12,32334380),(4,4,10,13740),(4,4,10,14302),(6,6,14,14496339471)]:
 a=run('mono_critical',n,m,k,t);b=run('tree_prune',n,m,k,t)
 if a['status'] in ('none','found') and b['status'] in ('none','found'):assert a['status']==b['status']
 r=dict(n=n,m=m,k=k,t=t,old=a,new=b);out.append(r);print(r,flush=True)
 Path('tree-results.json').write_text(json.dumps(out,indent=2)+'\n')
