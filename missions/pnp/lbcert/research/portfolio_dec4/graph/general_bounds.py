"""General free-complement binary bounds plus a paid inversion floor.
Numeric research only. Existing Lean rules justify the rule1/2/3 shape;
library exclusions and contraction need separate formal bridges.
"""
import collections,functools,itertools,json,re,time
from pathlib import Path
from general_core import full,active,compress,cofactor,census,orbit

@functools.lru_cache(200000)
def fixed(t,n,i,b):
    return cofactor(t,n,i,b)

@functools.lru_cache(200000)
def contraction(t,n,i,j,neg):
    assert i<j
    a=fixed(t,n,j,neg);b=fixed(t,n,j,not neg)
    m=sum(1<<x for x in range(1<<(n-1)) if x>>i&1)
    return (a&~m)|(b&m)

def decreases(t,n):
    """Max number of 1-to-0 transitions on an increasing Boolean cube chain."""
    score=[0]*(1<<n);prev=[None]*(1<<n)
    for x in range(1,1<<n):
        choices=[(score[x^(1<<i)]+int(bool(t>>(x^(1<<i))&1) and not(t>>x&1)),x^(1<<i)) for i in range(n) if x>>i&1]
        score[x],prev[x]=max(choices)
    chain=[];x=(1<<n)-1
    while x is not None:chain.append(x);x=prev[x]
    chain.reverse()
    d=score[-1];w=[(a,b) for a,b in zip(chain,chain[1:]) if (t>>a&1) and not(t>>b&1)]
    assert len(w)==d
    # d <= 2^r - 1; use bit_length(d).
    return d,d.bit_length(),chain

class Bounds:
    def __init__(self,library):
        self.index={}
        for n in range(1,5):
            _,idx=census(n);self.index[n]=idx
        self.library={(r['n'],r['table']):r['lower'] for r in library}
        self.extra={}
    @functools.lru_cache(None)
    def solve(self,t,n,mode):
        t,n,_=compress(t,n)
        if not n:return 0,('constant',)
        if t&1:t^=full(n)
        if n==1:return 0,('literal',)
        if mode and (n,t) in self.extra:return self.extra[n,t],('extra',n,t)
        if mode and n<=4:
            z=self.index[n][t]
            if (n,z) in self.library:return max(self.library[n,z],self.solve(t,n,0)[0]),('core',n,z)
        R={(i,c):fixed(t,n,i,c) for i in range(n) for c in (False,True)}
        B={ic:self.solve(q,n-1,mode)[0] for ic,q in R.items()}
        nc={ic:q not in (0,full(n-1)) for ic,q in R.items()}
        best=(n-1,('support',))
        for i in range(n):
            for c in (False,True):
                if nc[i,c] and B[i,c]+1>best[0]:best=(B[i,c]+1,('one',i,c))
            if nc[i,False] and nc[i,True]:
                b=min(B[i,False],B[i,True])+2
                if b>best[0]:best=(b,('two',i))
        def option(i,j,s,u):
            # i remains essential after fixing j to NOT u.
            ii=i-int(j<i)
            if ii not in active(R[j,not u],n-1):return 0
            return max([0]+[B[i,c]+(3 if c!=s else 2) for c in (False,True) if nc[i,c]])
        opts=[]
        for i,j in itertools.combinations(range(n),2):
            c=0
            if mode>=2:
                c=1+max(self.solve(contraction(t,n,i,j,neg),n-1,mode)[0] for neg in (False,True))
            for s,u in itertools.product((False,True),repeat=2):
                opts.append(max(c,option(i,j,s,u),option(j,i,u,s)))
        b=min(opts)
        if b>best[0]:best=(b,('three+contraction' if mode>=2 else 'three',))
        return best

def controls():
    # Independent NPN class counts and direct coordinate-transform replay.
    import random
    from general_core import adjacent,flip
    rng=random.Random(36051)
    for n,count in enumerate([2,4,14,222],1):
        c,idx=census(n);assert len(c)==count and len(idx)==1<<(1<<n)
        for _ in range(100):
            t=rng.randrange(1<<(1<<n))
            for i in range(n):
                q=sum((t>>(x^(1<<i))&1)<<x for x in range(1<<n))
                assert flip(t,n,i)==q
                assert idx[t]==idx[q]
            for i in range(n-1):
                q=sum((t>>(x^((1<<i)|(1<<(i+1))) if ((x>>i)^(x>>(i+1)))&1 else x)&1)<<x for x in range(1<<n))
                assert adjacent(t,n,i)==q
                assert idx[t]==idx[q]
    # Inversion formula versus all monotone maximal chains.
    for n in range(1,5):
        ps=list(itertools.permutations(range(n)))
        for t in range(1<<(1<<n)) if n<4 else [rng.randrange(65536) for _ in range(300)]:
            d,lb,chain=decreases(t,n)
            actual=0
            for order in ps:
                x=0;c=0
                for i in order:
                    y=x|1<<i;c+=int(bool(t>>x&1) and not(t>>y&1));x=y
                actual=max(actual,c)
            assert d==actual
    print('NPN transforms and chain DP controls passed',flush=True)

def main():
    controls()
    cores=json.load(open('binary-core.json'))
    B=Bounds(cores)
    for r in cores:
        if r['upper'] is not None:assert B.solve(r['table'],r['n'],0)[0]<=r['upper']
    data=json.load(open('value-snapshot.json'));rs=[];start=time.monotonic()
    for r in data['rows']:
        t=int(re.search(r'table (\d+)',r['title'])[1])
        d,paid,chain=decreases(t,6)
        b0=B.solve(t,6,0)[0];b1=B.solve(t,6,1)[0];b2=B.solve(t,6,2)[0]
        assert b0<=b1<=b2
        ub=r['value_max'];assert b2+paid<=ub,(r['id'],b0,b1,b2,paid,ub)
        rs.append(dict(id=r['id'],table=t,upper_hub=ub,baseline=b0+paid,core=b1+paid,contract=b2+paid,binary=[b0,b1,b2],decreases=d,not_floor=paid,chain=chain))
        if len(rs)%10==0:print('progress',len(rs),'matched',sum(q['contract']==q['upper_hub'] for q in rs),'elapsed',round(time.monotonic()-start,1),flush=True)
    print('distribution',collections.Counter((r['upper_hub'],r['baseline'],r['core'],r['contract']) for r in rs))
    print('gains core',sum(r['core']>r['baseline'] for r in rs),'contraction',sum(r['contract']>r['core'] for r in rs),'matches',sum(r['contract']==r['upper_hub'] for r in rs))
    print('near',[(r['id'],r['contract'],r['upper_hub'],r['not_floor']) for r in sorted(rs,key=lambda r:r['upper_hub']-r['contract'])[:25]])
    Path('general-bounds.json').write_text(json.dumps(dict(core_rows=len(cores),rows=rs),indent=2)+'\n')
if __name__=='__main__':main()
