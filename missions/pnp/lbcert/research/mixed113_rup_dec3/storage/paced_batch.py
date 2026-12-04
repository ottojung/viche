"""Explicit bounded migration, with fresh controller observation per conversion.
No controller dispatch, deletion of research contents or reserve changes."""
import time,sys,json,signal
from pathlib import Path
from collections import Counter
from sparse_index import convert,gitctl,log
from paced_maintenance import wait_for_controller
from missions.pnp import build_control
health=Path('/var/lib/lubko/wd/viche-state/pnp/staffing/health.json')
out=Path('paced-live.jsonl')
deadline=time.time()+float(sys.argv[1]);limit=int(sys.argv[2])
stop=False
def halt(*_):
 global stop
 stop=True
signal.signal(signal.SIGTERM,halt);signal.signal(signal.SIGINT,halt)
counts=Counter();saved=0;start=build_control.disk_headroom()
rows=[r for r in json.loads(Path('index-census.json').read_text()) if r['kind']=='empty-outside']
log(out,status='paced-start',device_available=start,deadline=deadline)
after=time.time()-20
for r in rows:
 if stop or time.time()>=deadline or counts['converted']>=limit:break
 free=build_control.disk_headroom()
 if free is None or free<8*1024**3:break
 if not wait_for_controller(health,after,min(deadline,time.time()+90)):
  print('stop: no fresh healthy controller observation',flush=True);break
 if stop or time.time()>=deadline:break
 try:
  res=convert(Path(r['path']),Path(gitctl.MIRROR),out,apply=True)
 except BlockingIOError:
  counts['busy']+=1;after=time.time();continue
 except Exception as e:
  log(out,status='paced-error',path=r['path'],detail=str(e)[:300]);print('STOP',type(e).__name__,str(e)[:300],flush=True);break
 after=time.time()
 counts[res['status']]+=1;saved+=res.get('saved',0)
 if res['status']=='converted':
  print('converted',counts['converted'],'saved MiB',round(saved/2**20,1),'free GiB',round(build_control.disk_headroom()/2**30,2),flush=True)
 if build_control.disk_headroom()>=13*1024**3:break
log(out,status='paced-finish',counts=dict(counts),saved=saved,device_before=start,device_after=build_control.disk_headroom())
print('FINAL',counts,saved,build_control.disk_headroom(),flush=True)
