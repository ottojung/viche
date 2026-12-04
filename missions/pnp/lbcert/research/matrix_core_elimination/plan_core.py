"""Choose low-cost exact-bound core and validate explicit separating pairs."""
import itertools,json,concurrent.futures
from pathlib import Path
from core_library import mandatory
from core_tree_bench import run
IDX={int(k):v for k,v in json.load(open('orbits.json'))['index'].items()}
CORE={x['table']:x for x in json.load(open('core-complete.json'))}
def score(z):
 a=next((q for q in z['trials'] if q['k']==z['lower']-1 and q['status']=='none'),None)
 return a.get('nodes',0) if a else 0
def item(r):
 t=r['table'];u=r['upper'];mr,mc=mandatory(t,6,6);opts=[]
 for rr in itertools.combinations(range(6),4):
  for cc in itertools.combinations(range(6),4):
   a=sum((t>>(i*6+j)&1)<<(4*x+y) for x,i in enumerate(rr) for y,j in enumerate(cc))
   if not 0<a<65535:continue
   z=CORE[IDX[a]];d=len(set(mr)-set(rr))+len(set(mc)-set(cc))
   if z['lower']+d!=u:continue
   opts.append(dict(core=a,canonical=z['table'],rows=rr,cols=cc,saved=d,core_lower=z['lower'],score=score(z)))
 opts.sort(key=lambda x:(x['score'],x['core_lower'],x['core']))
 trials=[]
 for c in opts[:3]:
  a=c['core'];k=c['core_lower']-1
  allp=[(i,j) for i in range(16) if a>>i&1 for j in range(16) if not a>>j&1]
  crit=[(i,j) for i,j in allp if i//4==j//4 or i%4==j%4]
  for pp in (crit,allp):
   q=run(a,k,pp,seconds=16,cap=3000000)
   trials.append(dict(c,pairs=pp,**q))
  if any(x['status']=='none' for x in trials):break
 best=min((x for x in trials if x['status']=='none'),key=lambda x:x['nodes']*len(x['pairs']),default=None)
 return dict(id=r['id'],table=t,k=u,witness=r['witness'],trials=trials,best=best)
if __name__=='__main__':
 rows=json.load(open('exact-combined.json'));out=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e:
  for x in e.map(item,rows):
   out.append(x);print(x['id'],x['k'],x['best'] and (x['best']['core'],x['best']['core_lower'],x['best']['nodes'],len(x['best']['pairs'])),flush=True)
   Path('core-plans.json').write_text(json.dumps(out,indent=2)+'\n')
 print('done',len(out),sum(x['best'] is not None for x in out),flush=True)
