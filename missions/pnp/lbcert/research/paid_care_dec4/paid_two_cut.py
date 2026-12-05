"""Exact two-cut observable resubstitution over any finite care domain.

All gates paid, arbitrary NOT allowed. Rebuild DAG from non-descendant
signals, including later wires; every accepted result is independently
replayed row by row. No lower-bound or kernel claim.
"""
import argparse, collections, itertools, json, random, time
from pathlib import Path
from missions.pnp.lbcert.generators.promise import gen

def opval(op,vs,full):
    if op=="not":return full^vs[0]
    if op=="and":return vs[0]&vs[1]
    return vs[0]|vs[1]

def inputs(n,rows):
    return gen.input_tables(n,rows)

def values(n,rows,g,force=None):
    w=inputs(n,rows);full=(1<<len(rows))-1;force=force or {}
    for i,(op,args) in enumerate(g,n):
        assert len(args)==(1 if op=="not" else 2) and all(0<=j<i for j in args)
        w.append(force[i] if i in force else opval(op,[w[j] for j in args],full))
    return w

def rebuild(n,rows,g,out,repl=None):
    repl=repl or {};w=inputs(n,rows);full=(1<<len(rows))-1;ret=[];memo={};seen={v:i for i,v in enumerate(w)}
    def go(e):
        if e in memo:return memo[e]
        if isinstance(e,int):
            if e<n:return e
            if e in repl:r=go(repl[e]);memo[e]=r;return r
            op,args=g[e-n]
        else:op,*args=e
        args=[go(x) for x in args]
        if op!="not":args.sort()
        z=opval(op,[w[x] for x in args],full)
        if z not in seen:
            seen[z]=len(w);w.append(z);ret.append((op,args))
        r=seen[z];memo[e]=r;return r
    root=go(out);live={root}
    for i in range(len(ret)-1,-1,-1):
        if n+i in live:live.update(ret[i][1])
    m={i:i for i in range(n)};ans=[]
    for i,(op,args) in enumerate(ret,n):
        if i in live:
            m[i]=n+len(ans);ans.append((op,[m[x] for x in args]))
    return ans,m[root]

def cones(n,g):
    dep=[0]*n
    for i,(op,args) in enumerate(g):dep.append((1<<i)|union(dep[j] for j in args))
    return dep
def union(xs):
    z=0
    for x in xs:z|=x
    return z

def cut_info(n,rows,g,out,cuts,allow,ceiling,rng):
    k=len(g);full=(1<<len(rows))-1;dep=cones(n,g);mask=union(1<<(j-n) for j in cuts)
    if any(dep[j]&(mask^(1<<(j-n))) for j in cuts):return None
    w=values(n,rows,g);available=[j for j in range(n+k) if not(dep[j]&mask)]
    fixed=0
    def walk(j):
        nonlocal fixed
        if j<n or j in cuts or fixed>>(j-n)&1:return
        fixed|=1<<(j-n)
        for a in g[j-n][1]:walk(a)
    walk(out)
    es=[(j,w[j],dep[j],0) for j in available]
    for a in available:
        if allow:es.append((("not",a),full^w[a],dep[a],1))
    for a,b in itertools.combinations(available,2):
        for op in ("and","or"):
            z=opval(op,[w[a],w[b]],full)
            if z not in (w[a],w[b]):
                es.append(((op,a,b),z,dep[a]|dep[b],1))
    es=[x for x in es if (fixed|x[2]).bit_count()+x[3]<=ceiling+1]
    return full,fixed,es

def one(n,rows,t,g,out,p,allow,ceiling,rng):
    info=cut_info(n,rows,g,out,(p,),allow,ceiling,rng)
    if not info:return []
    full,fixed,es=info
    lo=values(n,rows,g,{p:0})[out];hi=values(n,rows,g,{p:full})[out]
    care=lo^hi;want=(t^lo)&care
    assert not ((t^lo)&~care)
    h=[]
    def add(e,z,d,c):
        score=(fixed|d).bit_count()+c
        if z&care==want and score<=ceiling+1:h.append((score,rng.random(),e))
    for e,z,d,c in es:
        add(e,z,d,c)
        if allow:add(("not",e),full^z,d,c+1)
    # Filter by necessary AND/OR containment on the observable care bits.
    for op in ("and","or"):
        b=[(e,z&care,d,c) for e,z,d,c in es if (z&want)==want] if op=="and" else [(e,z&care,d,c) for e,z,d,c in es if not(z&care&~want)]
        rng.shuffle(b)
        for i,(e,z,d,c) in enumerate(b):
            for f,y,dd,cc in b[i+1:]:
                score=(fixed|d|dd).bit_count()+c+cc+1
                if score>ceiling+1:continue
                if opval(op,[z,y],care)==want:h.append((score,rng.random(),(op,e,f)))
    h.sort(key=lambda x:x[:2])
    return [({p:e},cost) for cost,_,e in h[:100]]

def two(n,rows,t,g,out,p,q,allow,ceiling,rng):
    info=cut_info(n,rows,g,out,(p,q),allow,ceiling,rng)
    if not info:return []
    full,fixed,es=info
    z00,z01,z10,z11=[values(n,rows,g,{p:a,q:b})[out] for a,b in ((0,0),(0,full),(full,0),(full,full))]
    # For each first replacement value, derive the second replacement's
    # exact care mask via the general two-input Boolean multiplexer.
    buckets={};hits=[]
    for ex,a,da,ca in es:
        lo=(z00&(full^a))|(z10&a)
        hi=(z01&(full^a))|(z11&a)
        care=lo^hi;want=(t^lo)&care
        if (t^lo)&~care:continue
        if care not in buckets:
            b=collections.defaultdict(list)
            for ey,y,dy,cy in es:b[y&care].append((ey,dy,cy))
            buckets[care]=b
        for ey,db,cb in buckets[care].get(want,[]):
            score=(fixed|da|db).bit_count()+ca+cb-int(ex==ey and ca==1)
            if score<=ceiling+1:hits.append((score,rng.random(),ex,ey))
    hits.sort(key=lambda x:x[:2])
    return [({p:e,q:f},cost) for cost,_,e,f in hits[:120]]

def search(n,rows,t,seed,seconds,rngseed,allow=True):
    rng=random.Random(rngseed);start=time.monotonic()
    seed=rebuild(n,rows,*seed);best=cur=seed
    assert gen.evaluate(n,rows,*seed)==t
    pool=[seed];seen={json.dumps(seed)};tries=0;hist=[]
    while time.monotonic()-start<seconds:
        if rng.random()<.23:cur=rng.choice(pool)
        g,out=cur;k=len(g)
        if not k:break
        cuts=rng.sample(range(n,n+k),2 if k>1 and rng.random()<.65 else 1)
        ceiling=len(best[0])+1+(rng.random()<.08)
        hs=(two(n,rows,t,g,out,*cuts,allow,ceiling,rng) if len(cuts)==2 else one(n,rows,t,g,out,*cuts,allow,ceiling,rng))
        tries+=1;options=[]
        for repl,_ in hs:
            cand=rebuild(n,rows,g,out,repl)
            assert gen.evaluate(n,rows,*cand)==t
            size=len(cand[0]);key=json.dumps(cand)
            if size<len(best[0]):
                best=cand;hist.append((tries,size,time.monotonic()-start))
                print("improved",rngseed,size,tries,flush=True)
                pool=[p for p in pool if len(p[0])<=size+2]
            if size<=len(best[0])+2 and key not in seen:
                seen.add(key);pool.append(cand);options.append(cand)
                if len(pool)>90:pool.pop(rng.randrange(len(pool)))
            if len(options)>=8:break
        if options:
            options.sort(key=lambda q:len(q[0]));cur=rng.choice(options[:4])
        if tries%1000==0:print("progress",rngseed,tries,len(best[0]),len(seen),flush=True)
    return dict(solution=best,initial=len(seed[0]),trials=tries,states=len(seen),history=hist,seconds=time.monotonic()-start)

def controls():
    rng=random.Random(42)
    for i in range(60):
        n=4;rows=list(range(1<<n));rng.shuffle(rows);rows=rows[:rng.randrange(8,17)]
        g=[]
        for j in range(8):
            op=rng.choice(("and","or","not"));g.append((op,rng.sample(range(n+j),1 if op=="not" else 2)))
        g,out=rebuild(n,rows,g,n+7);t=gen.evaluate(n,rows,g,out)
        if not g:continue
        for p in range(n,n+len(g)):
            for r,c in one(n,rows,t,g,out,p,True,len(g)+1,rng):
                assert gen.evaluate(n,rows,*rebuild(n,rows,g,out,r))==t
        for p,q in itertools.combinations(range(n,n+len(g)),2):
            for r,c in two(n,rows,t,g,out,p,q,True,len(g)+1,rng):
                assert gen.evaluate(n,rows,*rebuild(n,rows,g,out,r))==t
    print("60 arbitrary paid-DAG care-domain controls passed",flush=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--test",action="store_true");ap.add_argument("--seconds",type=float,default=180);a=ap.parse_args()
    if a.test:controls();return
    src=json.load(open("matrix-seed.json"));p=src["problem"];n,rows,t=gen.domain(p)
    q=search(n,rows,t,src["solution"],a.seconds,t)
    Path("matrix-paid-two-cut.json").write_text(json.dumps(dict(problem=p,**q),indent=2)+"\n")
    print("FINAL matrix",q["initial"],len(q["solution"][0]),q["trials"],flush=True)
if __name__=="__main__":main()
