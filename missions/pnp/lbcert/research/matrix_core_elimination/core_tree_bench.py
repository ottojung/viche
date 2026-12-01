"""Nonmemoized proof-tree cost screen for selected reusable core classes."""
import json,concurrent.futures,subprocess,time
from pathlib import Path
def run(t,k,pp,seconds=30,cap=15000000):
 s=f'4 4 {k} {cap} {t} {len(pp)}\n'+'\n'.join(f'{a} {b}' for a,b in pp)+'\n';st=time.monotonic()
 try:q=subprocess.run(['./core_tree'],input=s,text=True,capture_output=True,check=True,timeout=seconds).stdout.split()
 except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-st)
 return dict(status=q[0],nodes=int(q[1]),expanded=int(q[2]),starts=int(q[3]),seconds=time.monotonic()-st)
def item(r):
 t=r['table'];k=r['lower']-1;allp=[(i,j) for i in range(16) if t>>i&1 for j in range(16) if not t>>j&1];crit=[(i,j) for i,j in allp if i//4==j//4 or i%4==j%4]
 out=[]
 for pp in (crit,allp):
  a=run(t,k,pp);out.append(dict(pairs=pp,**a))
 best=min((x for x in out if x['status']=='none'),key=lambda x:x['nodes']*len(x['pairs']),default=None)
 return dict(table=t,k=k+1,attempts=out,best=best)
if __name__=='__main__':
 wanted={x['transfer']['canonical'] for x in json.load(open('exact-combined.json'))}
 rows=[r for r in json.load(open('core-complete.json')) if r['table'] in wanted]
 out=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e:
  for x in e.map(item,rows):
   out.append(x);print(x['table'],x['k'],[(len(a['pairs']),a['status'],a.get('nodes')) for a in x['attempts']],flush=True)
   Path('core-tree-results.json').write_text(json.dumps(out,indent=2)+'\n')
 print('done',len(out),sum(x['best'] is not None for x in out),flush=True)
