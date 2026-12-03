from rescue_pack import batch,gitctl
from missions.pnp import build_control
from pathlib import Path
import time,json
out=Path('rescue-live.jsonl');end=time.monotonic()+480
for i in range(18):
 if time.monotonic()>=end:break
 free=build_control.disk_headroom()
 if free is None or free>=12*1024**3:print('reserve restored',free,flush=True);break
 try:r=batch(gitctl.MIRROR,True,emergency=True)
 except BlockingIOError:r={'status':'busy'}
 except Exception as e:
  print('STOP',type(e).__name__,str(e)[:400],flush=True);break
 with out.open('a') as f:f.write(json.dumps(r,sort_keys=True)+'\n');f.flush()
 print(i,r,flush=True)
 if r['status'] in ('empty','deferred','not-smaller'):break
 time.sleep(.5)
print('FINAL',build_control.disk_headroom(),flush=True)
