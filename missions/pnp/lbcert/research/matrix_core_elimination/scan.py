import concurrent.futures,json,subprocess,time,collections
from pathlib import Path
from missions.pnp.lbcert.generators.promise import gen as p
def solve(t,n,m,k,seconds=12,cap=500000):
 st=time.monotonic()
 try:q=subprocess.run(['./mono'],input=f'{n} {m} {k} {cap} {t}\n',text=True,capture_output=True,check=True,timeout=seconds)
 except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-st)
 ls=q.stdout.splitlines();a=ls[0].split();r=dict(status=a[0],nodes=int(a[1]),hits=int(a[2]),starts=int(a[3]),seconds=time.monotonic()-st)
 if a[0]=='found':
  prob=('matrix',n,m,k,t,'Monotone2');_,rows,_=p.domain(prob);v=p.input_tables(n+m,rows);g=[]
  for line in ls[1:]:
   o,x,y,z=map(int,line.split());assert z==(x|y if o else x&y)
   g.append(('or' if o else 'and',[v.index(x),v.index(y)]));v.append(z)
  sol=(g,v.index(t));assert p.valid(prob,sol);r.update(witness=sol,upper=len(g))
 return r
def item(r):
 t=r['table'];lb=r['lower'];p0=('matrix',6,6,r['packet']['value_max'],t,'Monotone2')
 w=p.heuristic(p0,seconds=.22) or p.small_formula(p0)
 if w:assert p.valid(p0,w)
 ub=len(w[0]) if w else None;orig=ub;trials=[]
 for k in range(lb,min(lb+3,ub if ub is not None else p0[3]+1)):
  x=solve(t,6,6,k);trials.append(dict(k=k,**x))
  if x['status']=='none':lb=k+1
  elif x['status']=='found':w=x['witness'];ub=x['upper'];break
  else:break
 return dict(id=r['id'],table=t,old=r['lower'],lower=lb,upper=ub,baseline=orig,witness=w,trials=trials)
if __name__=='__main__':
 rows=[r for r in json.load(open('snapshot.json')) if r['offer']]
 out=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as e:
  for r in e.map(item,rows):
   out.append(r);print(len(out),r['id'],r['old'],r['lower'],r['upper'],[(x['k'],x['status']) for x in r['trials']],flush=True)
   Path('scan-results.json').write_text(json.dumps(out,indent=2)+'\n')
 print('finished',len(out),collections.Counter((r['lower'],r['upper']) for r in out),flush=True)
