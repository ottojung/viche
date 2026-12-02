"""Focused 5x5 exact numerical exclusions and support transfer for 6x6."""
import collections,itertools,json,random,subprocess,time,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[5]))
from missions.pnp.lbcert.generators.promise import gen as p
from census import catalogue,supports
from transfer import mandatory
from controls import inputs
def project(t,n,m,rr,cc):
    return sum((t>>(i*m+j)&1)<<(a*len(cc)+b) for a,i in enumerate(rr) for b,j in enumerate(cc))
def cores(t,n,m,k):
    for rr in itertools.combinations(range(n),k):
        for cc in itertools.combinations(range(m),k):
            a=project(t,n,m,rr,cc)
            if 0<a<(1<<(k*k))-1:
                yield rr,cc,a,sum(1<<i for i in rr)+sum(1<<(n+j) for j in cc)
def lower(t,n,m,idx,one,mono,allow):
    cs=[(mask,one[idx[a]]['lower'],mono[idx[a]]['lower']) for rr,cc,a,mask in cores(t,n,m,4)]
    mand=mandatory(t,n,m)
    ml=max([mand.bit_count()-1]+[k+(mand&~mask).bit_count() for mask,_,k in cs])
    if not allow:return ml
    nl=min(max([s.bit_count()]+[k+(s&~mask).bit_count() for mask,k,_ in cs]) for s in supports(t,n,m))
    return min(ml,nl)
def upper(t,n,m,allow):
    full=(1<<(n*m))-1;problem=('matrix',n,m,99,t,'FanInTwo' if allow else 'Monotone2')
    best=None;rng=random.Random(t)
    for inv in range(2 if allow else 1):
        target=full^t if inv else t
        expr=[]
        for tr in (False,True):
            expr.extend([p.grouped(n,m,target,tr),p.matrix_shared(n,m,target,tr,False),p.matrix_shared(n,m,target,tr,True)])
            expr.extend(p.rect_expr(n,m,target,rng,tr) for _ in range(8))
        for e in expr:
            if inv:e=('not',e)
            w=p.compact(problem,*p.compile_expr(n+m,e))
            if w and p.valid(problem,w) and sum(op=='not' for op,_ in w[0])<=allow and (best is None or len(w[0])<len(best[0])):best=w
    assert best
    return len(best[0]),best
def run(t,n,m,k,capnot,seconds=18,cap=1500000):
    start=time.monotonic()
    try:q=subprocess.run(['./paid36-v3'],input=f'{n} {m} {k} {cap} {t} {min(capnot,k)} 2\n',text=True,capture_output=True,check=True,timeout=seconds)
    except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-start)
    lines=q.stdout.splitlines();h=lines[0].split()
    r=dict(status=h[0],nodes=int(h[1]),hits=int(h[2]),starts=int(h[3]),prunes=int(h[4]),seconds=time.monotonic()-start)
    if h[0]=='found':
        values=inputs(n,m);g=[];full=(1<<(n*m))-1
        for l in lines[1:]:
            op,x,y,z=map(int,l.split())
            assert z==(x&y if op==0 else x|y if op==1 else full^x)
            g.append((['and','or','not'][op],[values.index(x)]+([values.index(y)] if op!=2 else [])));values.append(z)
        w=(g,values.index(t))
        assert p.valid(('matrix',n,m,k,t,'FanInTwo' if capnot else 'Monotone2'),w)
        assert sum(op=='not' for op,_ in g)<=capnot
        r.update(witness=w,upper=len(g))
    return r
def support_floor(t,rows,mono=False):
    sset=[mandatory(t,6,6)] if mono else supports(t,6,6)
    z=[]
    for s in sset:
        b=max([s.bit_count()-int(mono)]+[r['lower']+(s&~r['keep']).bit_count() for r in rows])
        z.append((b,s))
    return min(b for b,s in z),collections.Counter(b for b,s in z)
def main():
    t=int(sys.argv[1]);allow=int(sys.argv[2]);path=Path(f'focus5-{t}-{allow}.json')
    _,idx=catalogue();mono0=json.load(open('mono-core.json'));mono0=mono0['results'] if isinstance(mono0,dict) else mono0;mono={r['table']:r for r in mono0}
    one={r['table']:r for r in json.load(open('core-1.json'))}
    if path.exists():rows=json.loads(path.read_text())
    else:
        rows=[]
        for rr,cc,a,keep in cores(t,6,6,5):
            lb=lower(a,5,5,idx,one,mono,allow);ub,w=upper(a,5,5,allow)
            assert lb<=ub
            rows.append(dict(rows=rr,cols=cc,table=a,keep=keep,lower=lb,initial_lower=lb,upper=ub,witness=w,trials=[]))
    print('initial',allow,support_floor(t,rows,not allow),collections.Counter((r['lower'],r['upper']) for r in rows),flush=True)
    # Prioritize cores capable of raising the minimum support-wise floor.
    # Bounded experiment; no loops on an unchanged failed budget.
    start=time.monotonic()
    for attempt in range(42):
        fullfloor,hist=support_floor(t,rows,not allow)
        if fullfloor>=14:break
        def priority(r):
            if r['lower']>=r['upper']:return (-1,0,0)
            k=min(r['upper']-1,max(r['lower'],12-int(not allow)))
            while k>=r['lower'] and any(x['k']==k for x in r['trials']):k-=1
            if k<r['lower']:return (-1,0,0)
            z=dict(r,lower=k+1);others=[x if x is not r else z for x in rows]
            f,h=support_floor(t,others,not allow)
            return (f, -h.get(fullfloor,0), -k)
        r=max(rows,key=priority)
        if priority(r)[0]<0:break
        k=min(r['upper']-1,max(r['lower'],12-int(not allow)))
        while k>=r['lower'] and any(x['k']==k for x in r['trials']):k-=1
        a=run(r['table'],5,5,k,allow)
        r['trials'].append(dict(k=k,**a))
        if a['status']=='none':r['lower']=max(r['lower'],k+1)
        if a['status']=='found' and a['upper']<r['upper']:r.update(upper=a['upper'],witness=a['witness'])
        assert r['lower']<=r['upper']
        print('trial',attempt+1,'table',r['table'],'k',k,a['status'],'bounds',r['lower'],r['upper'],'full',support_floor(t,rows,not allow),'elapsed',round(time.monotonic()-start),flush=True)
        path.write_text(json.dumps(rows,indent=2)+'\n')
        if time.monotonic()-start>360:break
    print('FINAL',support_floor(t,rows,not allow),collections.Counter((r['lower'],r['upper']) for r in rows),flush=True)
    path.write_text(json.dumps(rows,indent=2)+'\n')
if __name__=='__main__':main()
