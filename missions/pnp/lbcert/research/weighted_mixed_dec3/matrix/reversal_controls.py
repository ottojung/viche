"""Compare the new forced-side guard with original on exact bounded tests."""
import subprocess,random,json,os,time
from pathlib import Path
r=random.Random(233313);rows=[]
for nr,nc,k in [(2,3,5),(3,3,6),(3,3,7),(3,4,7),(4,4,8)]:
 for _ in range(30):
  t=r.randrange(1,(1<<(nr*nc))-1);s=r.randrange(1,1<<(nr+nc))
  q=f'{nr} {nc} {k} 200000 {t} 1 3 {s} 1 1\n'
  rs=[]
  for exe in ('paid36-fast','paid36-reversal'):
   st=time.monotonic()
   try:
    x=subprocess.run(['./'+exe],input=q,text=True,capture_output=True,check=True,timeout=4,env={**os.environ,'CROSSCHECK_PARTITION':'1'})
    a=x.stdout.splitlines()[0].split();rs.append(dict(status=a[0],nodes=int(a[1]),seconds=time.monotonic()-st))
   except subprocess.TimeoutExpired:rs.append(dict(status='timeout'))
  if all(x['status'] in ('none','found') for x in rs):assert rs[0]['status']==rs[1]['status'],(q,rs)
  rows.append(dict(nr=nr,nc=nc,k=k,table=t,support=s,results=rs))
print('controls',len(rows),'completed agreement',sum(all(a['status'] in ('none','found') for a in x['results']) for x in rows),'node improvements',sum(len(x['results'])==2 and all('nodes'in q for q in x['results']) and x['results'][1]['nodes']<x['results'][0]['nodes'] for x in rows),flush=True)
Path('reversal-controls.json').write_text(json.dumps(rows,indent=2)+'\n')
