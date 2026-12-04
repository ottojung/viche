import random,subprocess,os,time,json
from pathlib import Path
r=random.Random(1204);rows=[]
# Direct arbitrary signal-bank control, using the exact original routine
# as oracle, not only matrix search states.
data=[]
for n in range(8,13):
 for mode in range(3):
  for _ in range(100):
   w=r.randrange(8,37);F=(1<<w)-1
   g=r.randrange(1,F);a=[r.randrange(1,F) for j in range(n)]
   data.append(' '.join(map(str,[n,mode,w,g,*a])))
x=subprocess.run(['./wide_test'],input='\n'.join(data)+'\n',text=True,capture_output=True,check=True,env={**os.environ,'CROSSCHECK_PARTITION':'1'},timeout=120)
assert len(x.stdout.splitlines())==len(data)
print('arbitrary banks',len(data),'exact comparisons pass',flush=True)
# Full search controls with 4x4 and 4x5 matrices; bounded to avoid host contention.
for n,m,k in [(4,4,8),(4,4,9),(4,5,9),(5,4,9)]:
 for _ in range(10):
  t=r.randrange(1,(1<<(n*m))-1);support=(1<<(n+m))-1
  q=f'{n} {m} {k} 20000 {t} 1 3 {support} 0 -1\n'
  a=[]
  for exe in ('paid36-fast','paid36-wide'):
   st=time.monotonic()
   try:
    v=subprocess.run(['./'+exe],input=q,text=True,capture_output=True,check=True,timeout=10,env={**os.environ,'CROSSCHECK_PARTITION':'1'})
    x=v.stdout.splitlines()[0].split();a.append(dict(status=x[0],nodes=int(x[1]),hits=int(x[2]),prunes=int(x[4]),seconds=time.monotonic()-st))
   except subprocess.TimeoutExpired:a.append(dict(status='timeout'))
  if all(x['status']!='timeout' for x in a):assert a[0]['status']==a[1]['status'] and a[0]['nodes']==a[1]['nodes'] and a[0]['prunes']==a[1]['prunes'],(q,a)
  rows.append(dict(n=n,m=m,k=k,table=t,results=a))
  Path('wide-controls.json').write_text(json.dumps(rows,indent=2)+'\n')
print('full search controls',len(rows),'completed agreements',sum(all(x['status']!='timeout' for x in q['results']) for q in rows),flush=True)
