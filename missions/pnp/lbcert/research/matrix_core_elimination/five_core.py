"""Targeted 5x5 lower-bound refinement for near-miss 6x6 values."""
import json,collections,itertools,subprocess,time,concurrent.futures
from pathlib import Path
from functools import lru_cache
from core_library import mandatory,lower
from missions.pnp.lbcert.generators.promise import gen as p
def minor(t,n,rr,cc):
 return sum((t>>(i*n+j)&1)<<(a*len(cc)+b) for a,i in enumerate(rr) for b,j in enumerate(cc))
def tr(t,n):
 return sum((t>>(i*n+j)&1)<<(j*n+i) for i in range(n) for j in range(n))
@lru_cache(maxsize=8192)
def canon5(t):
 return min(p.canonical('matrix',5,5,t)[0],p.canonical('matrix',5,5,tr(t,5))[0])
IDX={int(k):v for k,v in json.load(open('orbits.json'))['index'].items()}
LB={x['table']:x['lower'] for x in json.load(open('core-complete.json'))}
@lru_cache(maxsize=8192)
def corefloor(t):
 mr,mc=mandatory(t,5,5);lb=lower(t,5,5)
 for rr in itertools.combinations(range(5),4):
  for cc in itertools.combinations(range(5),4):
   z=minor(t,5,rr,cc)
   if not 0<z<65535:continue
   v=LB[IDX[z]]+len(set(mr)-set(rr))+len(set(mc)-set(cc))
   lb=max(lb,v)
 return lb
def run(t,k,seconds=16,cap=600000):
 st=time.monotonic()
 try:q=subprocess.run(['./mono_critical'],input=f'5 5 {k} {cap} {t}\n',capture_output=True,text=True,check=True,timeout=seconds).stdout.splitlines()[0].split()
 except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-st)
 return dict(status=q[0],nodes=int(q[1]),hits=int(q[2]),starts=int(q[3]),seconds=time.monotonic()-st)
def item(r):
 t=r['table'];u=len(r['witness'][0]);lb=r['lower'];mr,mc=mandatory(t,6,6)
 pool={}
 for rr in itertools.combinations(range(6),5):
  for cc in itertools.combinations(range(6),5):
   a=minor(t,6,rr,cc)
   if not 0<a<(1<<25)-1:continue
   z=canon5(a);d=len(set(mr)-set(rr))+len(set(mc)-set(cc));k=u-d-1
   if k<0 or k>13:continue
   b=corefloor(z)
   c=dict(table=a,canonical=z,rows=rr,cols=cc,saved=d,core_floor=b,k=k)
   key=(z,k)
   pool.setdefault(key,c)
 candidates=sorted(pool.values(),key=lambda x:(x['k']-x['core_floor'],-x['saved'],x['canonical'].bit_count()))
 trials=[]
 for c in candidates[:3]:
  if c['core_floor']>c['k']:s=dict(status='none-by-four-transfer')
  else:s=run(c['canonical'],c['k'])
  trials.append(dict(c,**s))
  if s['status'] in ('none','none-by-four-transfer'):
   return dict(id=r['id'],table=t,old=lb,lower=u,upper=u,witness=r['witness'],status='matched',best=trials[-1],trials=trials)
 return dict(id=r['id'],table=t,old=lb,lower=lb,upper=u,status='unknown',trials=trials)
if __name__=='__main__':
 a={x['id']:x for x in json.load(open('transfer-deep.json'))};w={}
 for f in ('scan-results.json','priority.json','lift-results.json'):
  for x in json.load(open(f)):
   if x.get('witness') is not None and (x['id'] not in w or len(x['witness'][0])<len(w[x['id']]['witness'][0])):
    w[x['id']]=x
 packets={x['id']:x for x in json.load(open('snapshot.json'))}
 rows=[dict(x,lower=a[g]['lower']) for g,x in w.items() if packets[g]['offer'] and len(x['witness'][0])==a[g]['lower']+1 and len(x['witness'][0])<=16]
 rows.sort(key=lambda x:-packets[x['id']]['points'])
 rows=rows[:25]
 print('cohort',len(rows),flush=True);out=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e:
  for x in e.map(item,rows):
   out.append(x);print(len(out),x['id'],x['old'],x['upper'],x['status'],[(y['k'],y['core_floor'],y['status']) for y in x['trials']],flush=True)
   Path('five-core-results.json').write_text(json.dumps(out,indent=2)+'\n')
 print('done',len(out),sum(x['status']=='matched' for x in out),flush=True)
