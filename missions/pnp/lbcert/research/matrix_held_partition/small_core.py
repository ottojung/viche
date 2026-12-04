"""Search cheaper submatrix exclusions for one held target, bounded."""
import json,itertools,concurrent.futures
from pathlib import Path
from rect_screen import mandatory,minor,run,p
t=14496339471;mr,mc=mandatory(t,6,6);seen=set();rows=[]
for n,m in ((2,6),(6,2),(3,4),(4,3),(3,5),(5,3),(3,6),(6,3),(4,5),(5,4)):
 for rr in itertools.combinations(range(6),n):
  for cc in itertools.combinations(range(6),m):
   z=minor(t,6,rr,cc)
   if not 0<z<(1<<(n*m))-1:continue
   d=len(set(mr)-set(rr))+len(set(mc)-set(cc));k=14-d
   c=p.canonical('matrix',n,m,z)[0]
   if (n,m,c,k) in seen:continue
   seen.add((n,m,c,k))
   # A cheap constructive witness removes a core from the lower-bound search.
   prob=('matrix',n,m,k,c,'Monotone2')
   w=p.small_formula(prob)
   if w and p.valid(prob,w):continue
   rows.append(dict(n=n,m=m,core=z,canonical=c,k=k,saved=d,rows=rr,cols=cc))
print('remaining after formula screen',len(rows),flush=True)
Path('small-plans.json').write_text(json.dumps(rows,indent=2)+'\n')
out=[]
def item(r):return dict(r,**run(r['canonical'],r['n'],r['m'],r['k'],cap=300000,seconds=12))
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e:
 for x in e.map(item,rows):
  out.append(x)
  if x['status']=='none' or len(out)%10==0:print(len(out),x['n'],x['m'],x['canonical'],x['status'],x.get('nodes'),flush=True)
  if len(out)%5==0 or x['status']=='none':Path('small-results.json').write_text(json.dumps(out,indent=2)+'\n')
Path('small-results.json').write_text(json.dumps(out,indent=2)+'\n')
print('done',len(out),sum(x['status']=='none' for x in out),flush=True)
