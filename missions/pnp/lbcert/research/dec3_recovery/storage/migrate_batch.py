"""Explicit operator batch; never scheduled, never rewrites active worktrees."""
import json,sys,time,signal
from collections import Counter
from pathlib import Path
from sparse_index import convert,gitctl,log
from missions.pnp import build_control
stop=False
def sig(s,f):
    global stop;stop=True
signal.signal(signal.SIGTERM,sig);signal.signal(signal.SIGINT,sig)
end=float(sys.argv[1]);limit=int(sys.argv[2]);c=Counter();saved=0
rows=[r for r in json.loads(Path('index-census.json').read_text()) if r['kind']=='empty-outside']
out=Path('index-migration.jsonl');before=build_control.disk_headroom()
log(out,status='batch-start',device_available=before,deadline=end)
for r in rows:
    if stop or time.time()>=end or c['converted']>=limit:break
    free=build_control.disk_headroom()
    if free is None or free<8*1024**3:
        print('emergency floor: stopping',free,flush=True);break
    try:
        res=convert(Path(r['path']),Path(gitctl.MIRROR),out,apply=True)
    except BlockingIOError: c['busy']+=1;time.sleep(.25);continue
    except (OSError,ValueError,AssertionError) as exc:
        c['error']+=1;log(out,status='batch-error',path=r['path'],reason=type(exc).__name__,detail=str(exc)[:200])
        # An unexpected semantic failure stops the batch, not skips it.
        print('STOP',r['gap'],type(exc).__name__,str(exc)[:200],flush=True);break
    except Exception as exc:
        c['other-error']+=1;log(out,status='batch-error',path=r['path'],reason=type(exc).__name__,detail=str(exc)[:200])
        print('STOP',r['gap'],type(exc).__name__,str(exc)[:200],flush=True);break
    c[res['status']]+=1;saved+=res.get('saved',0)
    if c['converted'] and c['converted']%10==0 and res['status']=='converted':
        print('progress',dict(c),'saved_MiB',round(saved/2**20,1),'device_free_GiB',round(build_control.disk_headroom()/2**30,3),'time',time.strftime('%H:%M:%S',time.gmtime()),flush=True)
    time.sleep(.08)
log(out,status='batch-finish',counts=dict(c),saved=saved,device_before=before,device_after=build_control.disk_headroom())
print('FINAL',dict(c),'saved',saved,'device_before',before,'device_after',build_control.disk_headroom(),flush=True)
