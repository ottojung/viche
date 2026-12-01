"""Projected semantic lower-bound search. Subsets of the promise relax the task."""
import json,time,subprocess,random
from pathlib import Path
def projection(t,cells):
 assert len(set(cells))==len(cells) and all(0<=x<36 for x in cells)
 w=[sum(1<<j for j,c in enumerate(cells) if (c//6==i if i<6 else c%6==i-6)) for i in range(12)]
 g=sum((t>>c&1)<<j for j,c in enumerate(cells))
 return w,g
def run(t,cells,k,cap=600000,seconds=25):
 w,g=projection(t,cells)
 if not 0<g<(1<<len(cells))-1:return dict(status='constant')
 s=f'12 {len(cells)} {k} {cap} {g}\n'+' '.join(map(str,w))+'\n'
 st=time.monotonic()
 try:p=subprocess.run(['./mono_project'],input=s,text=True,capture_output=True,check=True,timeout=seconds)
 except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-st)
 q=p.stdout.splitlines()[0].split()
 return dict(status=q[0],nodes=int(q[1]),hits=int(q[2]),starts=int(q[3]),seconds=time.monotonic()-st)
def main():
 t=7362289664;k=11
 # All nonempty rows and nonempty columns, then random single deletion.
 rs=[2,3,4,5];cs=[1,2,3,4,5]
 base=[i*6+j for i in rs for j in cs]
 a=run(t,base,k,seconds=60)
 print('base',len(base),a,flush=True)
 hist=[dict(cells=base,**a)]
 if a['status']!='none':return
 best=hist[0];rng=random.Random(12271);end=time.monotonic()+360
 for order in range(3):
  cells=base[:];choices=cells[:];rng.shuffle(choices)
  # Prefer removing cells in low-degree rows/columns, but require a
  # complete numerical exclusion on every retained sample.
  for x in choices:
   if time.monotonic()>end:break
   if x not in cells:continue
   c=[i for i in cells if i!=x]
   r=run(t,c,k,cap=min(600000,max(50000,best['nodes']*2)),seconds=18)
   hist.append(dict(cells=c,**r));print('try',len(c),x,r,flush=True)
   if r['status']=='none':
    cells=c
    if r['nodes']*len(c)<best['nodes']*len(best['cells']):best=hist[-1]
   Path('projection-results.json').write_text(json.dumps(dict(target=t,k=k,best=best,history=hist),indent=2)+'\n')
  if time.monotonic()>end:break
 print('best',best,flush=True)
if __name__=='__main__':main()
