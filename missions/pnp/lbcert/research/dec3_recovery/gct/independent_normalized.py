"""Cross-check normalized mixed-root arithmetic with independent representation.
Difference recurrence is obtained from the six individual exponent factors.
"""
import itertools, math, collections, functools, sys, json
p=int(sys.argv[1])
triples=list(itertools.combinations_with_replacement(range(p),3))
ifac=[pow(math.factorial(i),-1,p) for i in range(15)]
def coefficients(roots):
    v=[1]
    for r in roots:
        w=v+[0]
        for i,a in enumerate(v):w[i+1]=(w[i+1]-r*a)%p
        v=w
    return v
def expand(roots,m):
    c=coefficients(roots)
    assert len(m)==len(roots)
    m=list(m)
    while len(m)<15:
        m.append(-sum(c[j]*m[-j] for j in range(1,len(c)))%p)
    return [a*b%p for a,b in zip(m,ifac)]
def conv(a,b):
    v=[0]*15
    for i,x in enumerate(a):
        for j,y in enumerate(b[:15-i]):
            v[i+j]+=x*y
    return [x%p for x in v]
@functools.lru_cache(None)
def simple(x,t):return expand(x,[0,1,t])
zdb=collections.defaultdict(list)
for z in triples:
    x=expand(z,[0,0,1])
    v=conv(conv(x,x),x)
    zdb[tuple(v[7:])].append(z)
prefix={v[:3] for v in zdb}
counts=collections.Counter()
for a in triples:
    if a[0]!=0:break
    for b in triples:
        s=(sum(a)-sum(b))%p
        e=(sum(x*y for x,y in itertools.combinations(a,2))-sum(x*y for x,y in itertools.combinations(b,2)))%p
        for T in ([e*pow(s,-1,p)%p] if s else [] if e else range(p)):
            x,y=simple(a,T),simple(b,T)
            if x[:13]!=y[:13]:continue
            counts["compatible"]+=1
            # x=y up to order 12; Q=x²+xy+y²=3x² through 14.
            q=[3*v%p for v in conv(x,x)]
            for r in range(p):
                counts["normalized_trials"]+=1
                k=expand(a+b,[0,0,0,0,1,r])
                v=conv(k,q)
                assert v[6]==pow(8,-1,p)
                u=tuple(v[7:])
                counts["prefix"]+=u[:3] in prefix
                for z in zdb.get(u,[]):
                    counts["matches"]+=1
                    counts["unequal_z"]+=len(set(z))!=1
expected=dict(x.split("=") for x in open(f"norm-{p}.log").read().splitlines()[-1].split())
assert all(counts[k]==int(v) for k,v in expected.items() if k!="P"),(counts,expected)
print(json.dumps(dict(prime=p,counts=counts,reference_matches_native=True)),flush=True)
