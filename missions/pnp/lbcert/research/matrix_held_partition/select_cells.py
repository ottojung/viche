"""Search a smaller promise restriction retaining the exclusion."""
import json,random,subprocess,time,concurrent.futures
from pathlib import Path
from rect_screen import mandatory
T=14496339471
MR,MC=mandatory(T,6,6)
def inputs(cells):
 return [sum(1<<j for j,c in enumerate(cells) if (c//6==i if i<6 else c%6==i-6)) for i in range(12)]
def run(cells,cap=650000,seconds=18):
 w=inputs(cells);t=sum((T>>c&1)<<j for j,c in enumerate(cells));full=(1<<len(cells))-1
 if not 0<t<full:return dict(status='constant')
 # Every originally mandatory selector that becomes a constant
 # can be counted in the projection potential.
 d=sum(w[i] in (0,full) for i in MR)+sum(w[6+j] in (0,full) for j in MC)
 k=14-d
 s=f'12 {len(cells)} {k} {cap} {t}\n'+' '.join(map(str,w))+'\n'
 st=time.monotonic()
 try:q=subprocess.run(['./project_critical'],input=s,capture_output=True,text=True,check=True,timeout=seconds).stdout.splitlines()[0].split()
 except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-st,k=k,saved=d)
 return dict(status=q[0],nodes=int(q[1]),hits=int(q[2]),starts=int(q[3]),seconds=time.monotonic()-st,k=k,saved=d)
def worker(seed):
 rng=random.Random(seed)
 r=json.load(open('rect-results.json'))+json.load(open('small-results.json'))
 opts=[x for x in r if x.get('id','L-meta-124462')=='L-meta-124462' and x['status']=='none']
 opts.sort(key=lambda x:x['nodes']*x['n']*x['m'])
 x=opts[seed%len(opts)]
 base=[i*6+j for i in x['rows'] for j in x['cols']]
 z=run(base);assert z['status']=='none'
 best=dict(cells=base,**z);h=[best]
 for _ in range(2):
  c=base[:];order=c[:];rng.shuffle(order)
  for i in order:
   if i not in c:continue
   q=[j for j in c if j!=i];a=run(q)
   h.append(dict(cells=q,**a))
   if a['status']=='none':
    c=q
    if a['nodes']*len(q)<best['nodes']*len(best['cells']):best=h[-1]
  print('worker',seed,'round',_,best,flush=True)
 return dict(seed=seed,best=best,trials=h)
if __name__=='__main__':
 out=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
  for r in ex.map(worker,[0,1,2,3]):
   out.append(r);Path('select-results.json').write_text(json.dumps(out,indent=2)+'\n')
 print('best',min((r['best'] for r in out),key=lambda x:x['nodes']*len(x['cells'])),flush=True)
