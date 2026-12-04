"""Compare exact-root native engine outputs, not just speed."""
import json,subprocess,time,os
from pathlib import Path
cases=[]
for t,k in [(11708219482,13),(11708219482,14),(18609705132,12)]:
 p=Path(f'conditional-{t}-1-{k}.json')
 if not p.exists():continue
 d=json.loads(p.read_text())
 a=[r for r in d['trials'] if r['status'] in ('none','found')]
 a.sort(key=lambda r:-r['nodes'])
 for r in a[:6]:cases.append((4,4,r['table'],r['budget'],r['allowed'],0,-1))
cases += [(6,6,8400896020,13,4093,1,2),(6,6,1894317730,13,4095,1,2)]
rows=[]
for n,m,t,k,allow,exact,u in cases:
 out=[]
 for tool in ('paid36-root','paid36-fast'):
  start=time.monotonic();en=os.environ.copy()
  try:
   q=subprocess.run(['./'+tool],input=f'{n} {m} {k} 5000000 {t} {min(1,k) if not exact else k} 3 {allow} {exact} {u}\n',capture_output=True,text=True,timeout=40,check=True,env=en)
   h=q.stdout.splitlines()[0].split();out.append(dict(status=h[0],nodes=int(h[1]),hits=int(h[2]),starts=int(h[3]),prunes=int(h[4]),seconds=time.monotonic()-start))
  except subprocess.TimeoutExpired:out.append(dict(status='timeout',seconds=time.monotonic()-start))
 a,b=out
 if a['status']!='timeout' and b['status']!='timeout':
  assert {k:v for k,v in a.items() if k!='seconds'}=={k:v for k,v in b.items() if k!='seconds'},(a,b)
 rows.append(dict(case=[n,m,t,k,allow,exact,u],original=a,fast=b))
 print(rows[-1],flush=True);Path('partition-bench.json').write_text(json.dumps(rows,indent=2)+'\n')
print('FINAL',len(rows),flush=True)
