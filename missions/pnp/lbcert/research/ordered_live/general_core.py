"""Numerical, free-complement NPN library. No formal proof or desk operations."""
import collections,functools,itertools,json,subprocess,time
from pathlib import Path

@functools.lru_cache(8)
def masks(n):
    return tuple(sum(1<<x for x in range(1<<n) if x>>i&1) for i in range(n))

def full(n):return (1<<(1<<n))-1
def cofactor(t,n,i,b):
    return sum((t>>((x&((1<<i)-1))|((x>>i)<<(i+1))|(int(b)<<i))&1)<<x for x in range(1<<(n-1)))
def active(t,n):
    return tuple(i for i,m in enumerate(masks(n)) if (t&m)>> (1<<i) != t&(full(n)^m))
def compress(t,n):
    a=active(t,n)
    if len(a)==n:return t,n,a
    return sum((t>>sum(((x>>j)&1)<<i for j,i in enumerate(a))&1)<<x for x in range(1<<len(a))),len(a),a
def adjacent(t,n,i):
    m=masks(n)[i]&~masks(n)[i+1];q=(t^(t>>(1<<i)))&m
    return t^q^(q<<(1<<i))
def flip(t,n,i):
    m=masks(n)[i];s=1<<i
    return ((t&m)>>s)|((t&~m)<<s)
def orbit(t,n):
    seen={t};todo=[t]
    for a in todo:
        for b in [a^full(n)]+[flip(a,n,i) for i in range(n)]+[adjacent(a,n,i) for i in range(n-1)]:
            if b not in seen:seen.add(b);todo.append(b)
    return seen
def census(n):
    pending=set(range(1<<(1<<n)));idx={};classes=[]
    while pending:
        t=min(pending);o=orbit(t,n)
        assert t==min(o);pending-=o;idx.update((x,t) for x in o)
        classes.append(t)
    return classes,idx

def run(t,n,k,seconds=5,cap=500000):
    start=time.monotonic()
    try:
        p=subprocess.run(['./binary_screen'],input=f'{n} {k} {cap} {t:x}\n',text=True,capture_output=True,check=True,timeout=seconds)
    except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-start)
    h=p.stdout.split();assert h[0] in ('found','none','limit') and len(h)==3
    return dict(status=h[0],nodes=int(h[1]),hits=int(h[2]),seconds=time.monotonic()-start)
def atomic(path,x):
    path=Path(path);tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(x,indent=2)+'\n');tmp.replace(path)

def main():
    out=[]
    for n in range(1,5):
        cs,idx=census(n)
        classes=[t for t in cs if len(active(t,n))==n]
        print('width',n,'classes',len(cs),'essential',len(classes),flush=True)
        for t in classes:
            lo=n-1;hi=None;trials=[]
            for k in range(lo,11):
                a=run(t,n,k);trials.append(dict(k=k,**a))
                if a['status']=='none':lo=k+1
                elif a['status']=='found':hi=k;break
                else:break
            out.append(dict(n=n,table=t,lower=lo,upper=hi,trials=trials))
            atomic('binary-core.json',out)
            if len(out)%20==0 or hi!=lo:print('progress',len(out),'exact',sum(x['lower']==x['upper'] for x in out),'last',n,t,lo,hi,flush=True)
    print('DONE',len(out),'exact',sum(x['lower']==x['upper'] for x in out),'counts',collections.Counter((r['n'],r['lower'],r['upper']) for r in out),flush=True)

if __name__=='__main__':main()
