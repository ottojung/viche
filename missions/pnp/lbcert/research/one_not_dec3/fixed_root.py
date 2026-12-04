import json,subprocess,time,sys
from pathlib import Path
from conditional import replay
t,k,s,secs=map(int,sys.argv[1:5])
start=time.monotonic()
try:
 q=subprocess.run(['./paid36-fast'],input=f'6 6 {k} 12000000 {t} 1 3 {s} 1 1\n',text=True,capture_output=True,check=True,timeout=secs)
 ls=q.stdout.splitlines();h=ls[0].split()
 r=dict(status=h[0],nodes=int(h[1]),hits=int(h[2]),starts=int(h[3]),prunes=int(h[4]))
 if r['status']=='found':replay(t,6,6,s,k,1,ls[1:]);r['path']=ls[1:]
except subprocess.TimeoutExpired:r=dict(status='timeout')
r.update(table=t,k=k,support=s,u=1,seconds=time.monotonic()-start)
Path(f'fixed-{t}-{k}-{s}.json').write_text(json.dumps(r,indent=2)+'\n');print(r,flush=True)
