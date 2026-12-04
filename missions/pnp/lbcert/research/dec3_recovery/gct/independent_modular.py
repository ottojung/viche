"""Independent reference: polynomial recurrence + two convolutions; no C code."""
import itertools, math, collections, sys, functools, json
p=int(sys.argv[1])
triples=list(itertools.combinations_with_replacement(range(p),3))
invfact=[pow(math.factorial(j),-1,p) for j in range(15)]
def symmetric(a):
    x,y,z=a
    return ((x+y+z)%p,(x*y+y*z+z*x)%p,x*y*z%p)
def conv(a,b):
    out=[0]*15
    for i,x in enumerate(a):
        for j,y in enumerate(b[:15-i]):
            out[i+j]+=x*y
    return tuple(x%p for x in out)
@functools.lru_cache(None)
def series(a,d,t):
    s,e,f=symmetric(a)
    m=[0,d,t]
    while len(m)<15:
        m.append((s*m[-1]-e*m[-2]+f*m[-3])%p)
    v=tuple(x*y%p for x,y in zip(m,invfact))
    return conv(conv(v,v),v)
db=collections.Counter()
for a in triples:
    g=series(a,0,1)
    assert g[6]==pow(8,-1,p)
    db[tuple(g[7+i]*8%p for i in range(8))]+=1
prefix={k[:3] for k in db}
count=collections.Counter()
for a in triples:
    if a[0]!=0:break
    s,e,_=symmetric(a)
    for b in triples:
        count["pairs"]+=1
        t,f,_=symmetric(b)
        ds,de=(s-t)%p,(e-f)%p
        if ds: opts=[(1,de*pow(ds,-1,p)%p)]
        elif de:opts=[(0,1)]
        else:
            count["degenerate"]+=1
            opts=[(1,j) for j in range(p)]+[(0,1)]
        for d,v in opts:
            count["projective"]+=1
            x,y=series(a,d,v),series(b,d,v)
            z=tuple((u-w)%p for u,w in zip(x,y))
            assert all(w==0 for w in z[:6])
            if not z[6]:
                count["zero6"]+=1
                if not any(z[7:]):count["zero6_allzero"]+=1
                continue
            count["nonzero6"]+=1
            count["nonzeroD"]+=bool(d)
            r=tuple(w*pow(z[6],-1,p)%p for w in z[7:])
            count["match3"]+=r[:3] in prefix
            count["match8"]+=db[r]
            count["nonzeroDmatch"]+=db[r] if d else 0
expected=dict(x.split("=") for x in open(f"mod-{p}.log").read().splitlines()[-1].split())
assert all(count[k]==int(v) for k,v in expected.items() if k!="P"), (count,expected)
print(json.dumps(dict(prime=p,counts=count,reference_matches_native=True)),flush=True)
