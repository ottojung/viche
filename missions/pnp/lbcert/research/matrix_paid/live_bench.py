"""One-hot promise binary and total gate cost screening."""
import collections,concurrent.futures,json,subprocess,time
from pathlib import Path
def run(t,n,m,k,relax,seconds=12,cap=1000000):
    st=time.monotonic()
    try:
        p=subprocess.run(['./matrix_live'],input=f'{n} {m} {k} {relax} {cap} {t}\n',text=True,capture_output=True,check=True,timeout=seconds)
        x=p.stdout.split()
        return dict(status=x[0],nodes=int(x[1]),hits=int(x[2]),starts=int(x[3]),seconds=time.monotonic()-st)
    except subprocess.TimeoutExpired:
        return dict(status='timeout',seconds=time.monotonic()-st)

def item(r):
    t=r['table'];floor=r['lower'];bound=floor
    trials=[]
    # Try the free-complement floor first; if it succeeds, try actual paid
    # total gates. A bounded run says nothing about the true optimum.
    for k in range(floor,min(10,floor+3)):
        for relax in (1,0):
            x=run(t,5,5,k,relax)
            trials.append(dict(k=k,relax=relax,**x))
            if x['status']=='none':
                bound=max(bound,k+1);break
            if relax==0 and x['status']=='found':
                return dict(id=r['id'],table=t,lower=bound,upper=k,old=r['lower'],trials=trials)
        if not any(x['status']=='none' and x['k']==k for x in trials):
            break
    return dict(id=r['id'],table=t,lower=bound,upper=None,old=r['lower'],trials=trials)

if __name__=='__main__':
    rows=json.load(open('matrix-baseline.json'))
    # stratify by support and gap, then use the smallest structural floor first.
    groups=collections.defaultdict(list)
    for r in rows:groups[r['lower']].append(r)
    rs=[]
    for g in groups.values():
        g.sort(key=lambda r:(r['upper'] or 99,r['table']))
        rs.extend(g[:25])
    out=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as e:
        for x in e.map(item,rs):
            out.append(x);print(x['id'],x['old'],x['lower'],x['upper'],[(r['k'],r['relax'],r['status'],r.get('nodes')) for r in x['trials']],flush=True)
            Path('live-results.json').write_text(json.dumps(out,indent=2)+'\n')
    print('final',len(out),collections.Counter((x['old'],x['lower'],x['upper']) for x in out),flush=True)
