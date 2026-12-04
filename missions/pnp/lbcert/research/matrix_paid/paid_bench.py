"""Bounded exact paid-gate screening, with separately audited witnesses."""
import json,subprocess,collections,concurrent.futures,time
from pathlib import Path
from missions.pnp.lbcert.generators.promise import gen as p
def run(t,n,m,k,seconds=30,cap=3000000):
    st=time.monotonic()
    try:
        q=subprocess.run(['./matrix_paid'],input=f'{n} {m} {k} {cap} {t}\n',text=True,capture_output=True,check=True,timeout=seconds)
    except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-st)
    lines=q.stdout.splitlines();a=lines[0].split()
    r=dict(status=a[0],nodes=int(a[1]),hits=int(a[2]),starts=int(a[3]),seconds=time.monotonic()-st)
    if a[0]=='found':
        prob=('matrix',n,m,k,t,'FanInTwo');_,rows,_=p.domain(prob)
        vals=p.input_tables(n+m,rows);full=(1<<len(rows))-1;g=[]
        for line in lines[1:]:
            op,x,y,z=map(int,line.split())
            assert z==(x&y if op==0 else x|y if op==1 else full^x)
            g.append((('and','or','not')[op],[vals.index(x),vals.index(y)] if op<2 else [vals.index(x)]));vals.append(z)
        sol=(g,vals.index(t))
        assert p.valid(prob,sol)
        r.update(witness=sol,upper=len(g))
    return r
def item(r):
    t=r['table'];floor=r['lower'];out=[]
    for k in range(floor,min(floor+2,11)):
        x=run(t,5,5,k);out.append(dict(k=k,**x))
        if x['status']=='none':floor=k+1
        elif x['status']=='found':
            return dict(id=r['id'],table=t,lower=floor,upper=x['upper'],witness=x['witness'],trials=out)
        else:break
    return dict(id=r['id'],table=t,lower=floor,upper=None,trials=out)
if __name__=='__main__':
    r=json.load(open('live-results.json'))
    r=[x for x in r if x['upper'] is None];r.sort(key=lambda x:(x['lower'],x['table']))
    out=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as e:
        for x in e.map(item,r):
            out.append(x);print(x['id'],x['lower'],x['upper'],[(r['k'],r['status'],r.get('nodes')) for r in x['trials']],flush=True)
            Path('paid-results.json').write_text(json.dumps(out,indent=2)+'\n')
    print('final',len(out),collections.Counter((x['lower'],x['upper']) for x in out),flush=True)
