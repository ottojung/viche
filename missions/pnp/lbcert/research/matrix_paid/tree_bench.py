"""Select exact witnesses and measure nonmemoized certificate search cost."""
import json,collections,subprocess,time,random,concurrent.futures
from pathlib import Path
def pairs(t):
    p=[i for i in range(25) if t>>i&1];q=[i for i in range(25) if not t>>i&1]
    allp=[(a,b) for a in p for b in q]
    critical=[(a,b) for a,b in allp if a//5==b//5 or a%5==b%5]
    return critical,allp
def screen(t,k,pp,cap=8000000,seconds=25):
    st=time.monotonic()
    text=f'5 5 {k} {cap} {t} {len(pp)}\n'+'\n'.join(f'{a} {b}' for a,b in pp)+'\n'
    try:
        q=subprocess.run(['./matrix_tree'],input=text,text=True,capture_output=True,check=True,timeout=seconds).stdout.split()
        return dict(status=q[0],nodes=int(q[1]),expanded=int(q[2]),starts=int(q[3]),seconds=time.monotonic()-st)
    except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-st)
def item(r):
    t=r['table'];k=r['upper']-1;crit,allp=pairs(t)
    attempts=[]
    # Full table, then reduced set; same formal validity. Compare actual
    # nodes * number of pairs as rough cost rather than promise Lean time.
    best=None
    for p in (allp,crit):
        x=screen(t,k,p);attempts.append(dict(pairs=len(p),**x))
        if x['status']=='none':
            cost=x['nodes']*len(p)
            if best is None or cost<best['cost']:best=dict(pairs=p,cost=cost,**x)
    return dict(id=r['id'],table=t,k=k+1,witness=r['witness'],attempts=attempts,best=best)
if __name__=='__main__':
    r=json.load(open('recovered.json'));rows=[x for x in r if x['status']=='found' and x['upper']==x['lower']];out=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e:
        for x in e.map(item,rows):
            out.append(x);print(x['id'],x['k'],x['attempts'],flush=True)
            Path('tree-results.json').write_text(json.dumps(out,indent=2)+'\n')
    print('final',len(out),sum(x['best'] is not None for x in out),flush=True)
