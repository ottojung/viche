"""One-NOT and general 4x4 orbit census, native-only numerical bounds."""
import json,collections,itertools,subprocess,time,sys
from pathlib import Path
from controls import inputs,run
def transpose(t,n=4):
    return sum((t>>(i*n+j)&1)<<(j*n+i) for i in range(n) for j in range(n))
def orbit(t):
    ps=list(itertools.permutations(range(4)));rows=[(t>>(4*i))&15 for i in range(4)]
    out=set()
    for c in ps:
        rr=[sum((v>>j&1)<<q for q,j in enumerate(c)) for v in rows]
        for p in ps:
            a=sum(rr[i]<<(4*q) for q,i in enumerate(p));out.add(a);out.add(transpose(a))
    return out
def catalogue():
    unseen=set(range(1,65535));idx={};classes=[]
    while unseen:
        t=min(unseen);o=orbit(t);assert t==min(o)
        classes.append(t);unseen-=o;idx.update((u,t) for u in o)
    assert len(idx)==65534
    return classes,idx
def supports(t,n,m):
    rows=[(t>>(i*m))&((1<<m)-1) for i in range(n)]
    cols=[sum((t>>(i*m+j)&1)<<i for i in range(n)) for j in range(m)]
    rs=[0]+[s for s in range(1,1<<n) if len({rows[i] for i in range(n) if s>>i&1})==1]
    cs=[0]+[s for s in range(1,1<<m) if len({cols[i] for i in range(m) if s>>i&1})==1]
    return [((1<<(n+m))-1)^(r|(c<<n)) for r in rs for c in cs]
def subcores(t,n=6,m=6):
    for rr in itertools.combinations(range(n),4):
        for cc in itertools.combinations(range(m),4):
            a=sum((t>>(i*m+j)&1)<<(4*x+y) for x,i in enumerate(rr) for y,j in enumerate(cc))
            if 0<a<65535:
                mask=sum(1<<i for i in rr)+sum(1<<(n+j) for j in cc)
                yield rr,cc,a,mask
def save(path,rows):
    p=Path(path);q=p.with_suffix('.tmp');q.write_text(json.dumps(rows,indent=2)+'\n');q.replace(p)
def core_search(t,upper,capnot,seconds=10,cap=800000):
    lower=min(s.bit_count() for s in supports(t,4,4))-1
    orig=lower; trials=[]; witness=None
    # Descend from known upper, establish a bound with one exhaustive screen.
    while upper>lower:
        k=upper-1
        try:r=run(4,4,k,t,min(capnot,k),1,limit=cap,seconds=seconds)
        except subprocess.TimeoutExpired:r=dict(status='timeout')
        trials.append(dict(k=k,**r))
        if r['status']=='none':lower=upper;break
        if r['status']=='found':
            upper=len(r['path']);witness=r['path'];continue
        # Try an intermediate budget rather than pretending the cap means exclusion.
        k=(lower+k)//2
        if k<upper-1:
            try:r=run(4,4,k,t,min(capnot,k),1,limit=cap,seconds=seconds)
            except subprocess.TimeoutExpired:r=dict(status='timeout')
            trials.append(dict(k=k,**r))
            if r['status']=='none':lower=k+1
            elif r['status']=='found':
                upper=len(r['path']);witness=r['path'];continue
        break
    return dict(table=t,lower=lower,upper=upper,structural=orig,trials=trials,witness=witness)
def main():
    capnot=int(sys.argv[1]);path=Path(f'core-{capnot}.json')
    rows=json.loads(path.read_text()) if path.exists() else []
    classes,idx=catalogue();mono0=json.load(open('mono-core.json'))
    if isinstance(mono0,dict):mono0=mono0['results']
    mono={x['table']:x for x in mono0};assert set(mono)==set(classes)
    focus=[6852223361,15985091105]
    source=json.load(open('snapshot.json'));freq=collections.Counter(idx[a] for t in focus for _,_,a,_ in subcores(t))
    freq2=collections.Counter(idx[a] for x in source for _,_,a,_ in subcores(x['table']))
    classes.sort(key=lambda t:(-freq[t],-freq2[t],t))
    seen={x['table'] for x in rows};start=time.monotonic()
    for t in classes:
        if t in seen:continue
        ub=mono[t]['upper'];assert ub is not None
        r=core_search(t,ub,capnot);rows.append(r);save(path,rows)
        if len(rows)%5==0 or t==classes[0]:
            print('progress',len(rows),'exact',sum(x['lower']==x['upper'] for x in rows),'less than monotone',sum(x['upper']<mono[x['table']]['upper'] for x in rows),'last',t,r['lower'],r['upper'],'elapsed',round(time.monotonic()-start),flush=True)
    print('DONE',len(rows),'exact',sum(x['lower']==x['upper'] for x in rows),flush=True)
if __name__=='__main__':main()
