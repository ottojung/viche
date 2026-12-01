import json,subprocess,time,concurrent.futures,resource
from pathlib import Path
def run(exe,t,n,m,k,seconds=90,cap=5000000):
 st=time.monotonic();u=resource.getrusage(resource.RUSAGE_CHILDREN)
 try:q=subprocess.run(['./'+exe],input=f'{n} {m} {k} {cap} {t}\n',capture_output=True,text=True,check=True,timeout=seconds)
 except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-st,cpu=resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime-u.ru_utime)
 a=q.stdout.splitlines()[0].split()
 return dict(status=a[0],nodes=int(a[1]),hits=int(a[2]),starts=int(a[3]),seconds=time.monotonic()-st,cpu=resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime-u.ru_utime)
if __name__=='__main__':
 r=json.load(open('priority.json'))
 rows=[(x['id'],x['table'],q['k'],q) for x in r for q in x['trials'] if q['status']=='none']
 out=[]
 for gid,t,k,old in rows:
  orig=run('mono',t,6,6,k,seconds=180);a=run('mono_critical',t,6,6,k,seconds=180)
  print(gid,k,'old',orig,'new',a,flush=True)
  if a['status']=='none' and orig['status']=='none':assert a['nodes']==orig['nodes'] and a['hits']==orig['hits']
  out.append(dict(id=gid,table=t,k=k,old=orig,new=a))
  Path('critical-compare.json').write_text(json.dumps(out,indent=2)+'\n')
