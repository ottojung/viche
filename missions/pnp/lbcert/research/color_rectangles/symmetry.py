"""Translation-invariant rectangle covers of incidence complements.
Enumerate maximal rectangles, then orbits of a checked automorphism.
A failure excludes only invariant covers, not arbitrary rectangles.
"""
import argparse,collections,json,math,time
from pathlib import Path

def bits(x):
    while x:
        b=x&-x;yield b.bit_length()-1;x^=b
def union(xs):
    u=0
    for x in xs:u|=x
    return u
def perm_mask(x,p):
    return sum(1<<p[i] for i in bits(x))
def columns(rows,nc):
    return [sum(1<<i for i,r in enumerate(rows) if r>>j&1) for j in range(nc)]
def automorphism(rows,nc,rp):
    cs=columns(rows,nc);ix={c:i for i,c in enumerate(cs)}
    assert len(ix)==len(cs) and sorted(rp)==list(range(len(rows)))
    cp=[ix.get(perm_mask(c,rp),-1) for c in cs]
    if sorted(cp)!=list(range(nc)):return None
    assert all(bool(rows[i]>>j&1)==bool(rows[rp[i]]>>cp[j]&1) for i in range(len(rows)) for j in range(nc))
    return cp
def maximal(rows,nc):
    n=len(rows);full=(1<<nc)-1
    z=[full^r for r in rows];inter={full}
    for c in z:
        inter|={m&c for m in inter}
        inter.discard(0)
    boxes={(sum(1<<i for i,r in enumerate(z) if c&r==c),c) for c in inter}
    return boxes-{b for b in boxes if not all(b)}
def orbit(x,f):
    o={x};y=f(x)
    while y!=x:
        if y in o:raise ValueError('not a permutation')
        o.add(y);y=f(y)
    return o
def catalogue(rows,nc,boxes,rp,cp):
    cells={(i,j) for i,r in enumerate(rows) for j in range(nc) if not r>>j&1}
    remain=set(cells);reps=[]
    while remain:
        p=min(remain);o=orbit(p,lambda t:(rp[t[0]],cp[t[1]]))
        assert o<=remain;remain-=o;reps.append(p)
    remain=set(boxes);out={}
    def trans(b):return perm_mask(b[0],rp),perm_mask(b[1],cp)
    while remain:
        b=next(iter(remain));o=orbit(b,trans)
        assert o<=remain;remain-=o
        # Cover restricted to a single representative of each cell orbit.
        byrow=[0]*len(rows)
        for r,c in o:
            for i in bits(r):byrow[i]|=c
        m=sum(1<<j for j,(i,c) in enumerate(reps) if byrow[i]>>c&1)
        if m:
            old=out.get(m)
            if old is None or len(o)<len(old):out[m]=sorted(o)
    return out,reps

class Index:
    def __init__(self,masks,width):
        self.masks=masks;self.all=(1<<len(masks))-1
        bufs=[bytearray((len(masks)+7)//8) for _ in range(width)]
        for j,m in enumerate(masks):
            for i in bits(m):bufs[i][j//8]|=1<<(j%8)
        self.index=[int.from_bytes(x,'little') for x in bufs]
        self.freq=[x.bit_count() for x in self.index]
        self.order=sorted(range(width),key=lambda i:self.freq[i])
        self.max=max((m.bit_count() for m in masks),default=0)
    def covering(self,u):
        v=self.all
        for i in self.order:
            if u>>i&1:
                v&=self.index[i]
                if not v:break
        return v
    def choose(self,u):
        return next(i for i in self.order if u>>i&1)
    def pair(self,u,end):
        if not u:return ()
        v=self.covering(u)
        if v:return ((v&-v).bit_length()-1,)
        if u.bit_count()>2*self.max:return None
        c=self.choose(u)
        for j in bits(self.index[c]):
            if time.monotonic()>=end:raise TimeoutError
            rem=u&~self.masks[j]
            if rem.bit_count()>self.max:continue
            q=self.covering(rem)
            if q:return j,(q&-q).bit_length()-1
        return None
    def triple(self,u,end):
        p=self.pair(u,end)
        if p is not None:return p
        if u.bit_count()>3*self.max:return None
        c=self.choose(u);ix=sorted(bits(self.index[c]),key=lambda j:-self.masks[j].bit_count())
        for z,j in enumerate(ix):
            if time.monotonic()>=end:raise TimeoutError
            r=u&~self.masks[j]
            if r.bit_count()>2*self.max:continue
            p=self.pair(r,end)
            if p is not None:return (j,*p)
            if z%100==0:print('triple progress',z,'of',len(ix),flush=True)
        return None
def audit(rows,nc,cover,k):
    return len(cover)<=k and all(0<a<(1<<len(rows)) and 0<b<(1<<nc) for a,b in cover) and all(any(a>>i&1 and b>>j&1 for a,b in cover)==(not bool(rows[i]>>j&1)) for i in range(len(rows)) for j in range(nc))

def run(d,rp,k,secs,out):
    rows=d['rows'];nc=d['nc'];cp=automorphism(rows,nc,rp)
    if cp is None:raise ValueError('not automorphism')
    order=math.lcm(*(len(orbit(i,lambda j:rp[j])) for i in range(len(rp))),*(len(orbit(i,lambda j:cp[j])) for i in range(len(cp))))
    if order not in (5,7) or k%order or k//order not in (2,3):
        raise ValueError("supported experiment: order 5 or 7, two or three long orbits")
    print('order',order,'rowperm',rp,'colperm',cp,flush=True)
    st=time.monotonic();boxes=maximal(rows,nc);print('maximal',len(boxes),'secs',time.monotonic()-st,flush=True)
    by,reps=catalogue(rows,nc,boxes,rp,cp);target=(1<<len(reps))-1
    print('orbits',len(by),'sizes',collections.Counter(len(o) for o in by.values()),'cells',len(reps),'secs',time.monotonic()-st,flush=True)
    fixed=[m for m,o in by.items() if len(o)==1];long=[m for m,o in by.items() if len(o)==order]
    assert all(len(o) in (1,order) for o in by.values())
    end=time.monotonic()+secs
    I=Index(long,len(reps));F=Index(fixed,len(reps));uf=union(fixed);u=target&~uf
    record=dict(k=k,order=order,boxes=len(boxes),orbits=len(by),fixed=len(fixed),long=len(long),cells=len(reps),unfixed_cells=u.bit_count(),max_long=I.max,attempts=[])
    sol=None
    # Exact 2 or 3 long-orbit only; preserve the distinction from general covers.
    try:
        q=I.pair(target,end) if k//order==2 else I.triple(target,end)
        record['attempts'].append(dict(case='long-only',status='found' if q is not None else 'none'))
        if q is not None:sol=[long[i] for i in q]
    except TimeoutError:record['attempts'].append(dict(case='long-only',status='timeout'))
    if sol is None:
        # At most two moving orbits. For mixed repair, first cover all
        # cells impossible for fixed rectangles, then solve remaining
        # fixed cover by exact bounded DFS.
        def fix(r,budget):
            if not r:return ()
            if budget<=0 or r.bit_count()>budget*F.max:return None
            if time.monotonic()>=end:raise TimeoutError
            hit=F.covering(r)
            if hit:return ((hit&-hit).bit_length()-1,)
            c=F.choose(r)
            for j in bits(F.index[c]):
                t=fix(r&~fixed[j],budget-1)
                if t is not None:return (j,*t)
            return None
        try:
            for l in range(min(2,k//order-1),-1,-1):
                b=k-l*order;checks=0
                if l==0:combos=[()]
                elif l==1:combos=((j,) for j in bits(I.covering(u)))
                else:
                    if not u:raise ValueError('unexpected complete fixed cover: unsupported experiment')
                    c=I.choose(u)
                    def pairs():
                        for i in bits(I.index[c]):
                            if time.monotonic()>=end:raise TimeoutError
                            for j in bits(I.covering(u&~long[i])):
                                yield i,j
                    combos=pairs()
                for ids in combos:
                    if time.monotonic()>=end:raise TimeoutError
                    checks+=1
                    r=target&~union(long[j] for j in ids)
                    if r&~uf:continue
                    f=fix(r,b)
                    if f is not None:
                        sol=[long[j] for j in ids]+[fixed[j] for j in f];break
                record['attempts'].append(dict(case=f'{l}-long+{b}-fixed',checks=checks,status='found' if sol is not None else 'none'))
                if sol is not None:break
        except TimeoutError:record['attempts'].append(dict(case='mixed',status='timeout'))
    cover=sum((by[m] for m in sol),[]) if sol is not None else None
    if cover is not None:assert audit(rows,nc,cover,k)
    record.update(cover=cover,seconds=time.monotonic()-st)
    out.write_text(json.dumps(record,indent=2)+'\n')
    print(record,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('output',type=Path);p.add_argument('--seconds',type=float,default=300);p.add_argument('--step',type=int,default=3);a=p.parse_args()
    d=json.loads(a.input.read_text());n=len(d['rows'])
    rp=[(i+a.step)%n for i in range(n)] if n==21 else [5*(i//5)+((i%5+1)%5) for i in range(n)]
    if automorphism(d['rows'],d['nc'],rp) is None and n==25:rp=[(i+5)%25 for i in range(n)]
    run(d,rp,d['k'],a.seconds,a.output)
