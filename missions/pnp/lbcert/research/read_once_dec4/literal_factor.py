"""Constructive literal-cover factoring on six-bit truth tables; never a lower bound."""
import itertools,random,time,json
from pathlib import Path
from functools import lru_cache
from decomp import X,NOT,AND,OR,ZERO,ONE,rank,eval_expr,combine,gen
N=6;F=(1<<64)-1
V=gen.input_masks(N)
L=tuple(V)+tuple(F^x for x in V)
LE=tuple(X(i) for i in range(N))+tuple(NOT(X(i)) for i in range(N))
def mask(c):
    v=F
    for i in range(2*N):
        if c>>i&1:v&=L[i]
    return v
CUBES=[sum(1<<(i+(N if x==2 else 0)) for i,x in enumerate(a) if x)
       for a in itertools.product(range(3),repeat=N)]
CM={c:mask(c) for c in CUBES}
def prime(t):
    return tuple(c for c in CUBES if CM[c]&~t==0 and
                 all(CM[c^(1<<i)]&~t for i in range(2*N) if c>>i&1))
def covers(t,ps,limit=2000):
    by={i:[c for c in ps if CM[c]>>i&1] for i in range(64) if t>>i&1}
    seen=set();out=[]
    def go(rem,chosen):
        key=frozenset(chosen)
        if key in seen or len(out)>=limit:return
        seen.add(key)
        if not rem:
            if all((t&~__import__('functools').reduce(int.__or__,(CM[c] for c in chosen if c!=d),0)) for d in chosen):
                out.append(tuple(sorted(chosen)))
            return
        bit=min((i for i in by if rem>>i&1),key=lambda i:len(by[i]))
        for c in by[bit]:go(rem&~CM[c],chosen+(c,))
    go(t,())
    return out
def join(es,op,rng):
    es=list(es)
    if not es:return ONE if op is AND else ZERO
    rng.shuffle(es)
    while len(es)>1:
        a=es.pop();b=es.pop();es.append(op(a,b))
        if len(es)>2 and rng.random()<.5:rng.shuffle(es)
    return es[0]
def lit(c,rng):
    return join([LE[i] for i in range(2*N) if c>>i&1],AND,rng)
def normalize(cs):
    a=[]
    for c in sorted(set(cs),key=lambda c:(c.bit_count(),c)):
        if not any(d&c==d for d in a):a.append(c)
    return tuple(sorted(a))
def factor(cs,rng):
    if not cs:return ZERO
    if 0 in cs:return ONE
    if len(cs)==1:return lit(cs[0],rng)
    common=cs[0]
    for c in cs:common&=c
    if common:return AND(lit(common,rng),factor(normalize(c&~common for c in cs),rng))
    ds={1<<i for i in range(2*N)}
    ds.update(a&b for a,b in itertools.combinations(cs,2) if a&b)
    opts=[]
    for d in ds:
        group=tuple(c for c in cs if c&d==d)
        if len(group)>=2:opts.append(((len(group)-1)*d.bit_count(),d,group))
    if not opts or rng.random()<.08:return join([lit(c,rng) for c in cs],OR,rng)
    opts.sort(reverse=True)
    _,d,g=rng.choice(opts[:min(len(opts),rng.choice((1,2,3,5)))])
    return OR(AND(lit(d,rng),factor(normalize(c&~d for c in g),rng)),
              factor(normalize(set(cs)-set(g)),rng))
def search(t,seconds=60):
    rng=random.Random(16546);deadline=time.monotonic()+seconds
    sets=[]
    for flip in (0,1):
        v=t^(F if flip else 0);ps=prime(v);cc=covers(v,ps)
        print('polarity',flip,'primes',len(ps),'covers',len(cc),flush=True)
        sets.extend((flip,c) for c in cc)
    if not sets:return
    best=(99,99);seen=set();trials=0;phase=0
    while time.monotonic()<deadline:
        flip,c=rng.choice(sets);e=factor(c,rng);e=NOT(e) if flip else e
        if e in seen:continue
        seen.add(e);trials+=1
        assert eval_expr(N,e)==t
        r=rank(e)[:2]
        if r<best:best=r;print('best',best,'trials',trials,flush=True)
        if r[1]>11:continue
        phase+=1
        w=combine(N,e,t,11)
        if w:
            assert gen.valid((N,t,11),w)
            print('FOUND',w,flush=True)
            Path('lib-16546-witness.json').write_text(json.dumps({'gap':'L-lib-16546','target':t,'witness':w})+'\n');return
    print('DONE',trials,'phase tests',phase,'best',best,flush=True)
if __name__=='__main__':search(18446743181958556208)
