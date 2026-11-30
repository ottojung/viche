"""Two-cut truth-table resynthesis for tiny monotone DAGs. Research only."""
from itertools import combinations
from time import monotonic

def values(n,gs,force=None):
    full=(1<<(1<<n))-1
    v=[sum(1<<x for x in range(1<<n) if x>>i&1) for i in range(n)]
    force=force or {}
    for j,(op,(a,b)) in enumerate(gs,n):
        if j in force:z=force[j]
        elif op=='and':z=v[a]&v[b]
        elif op=='or':z=v[a]|v[b]
        else:raise ValueError('not monotone')
        v.append(z)
    return v

def compact(n,gs,out,reps):
    cache={i:i for i in range(n)};unique={};res=[]
    def intern(op,a,b):
        if a==b:return a
        a,b=sorted((a,b));key=op,a,b
        if key not in unique:
            unique[key]=n+len(res);res.append((op,[a,b]))
        return unique[key]
    def term(e):
        if isinstance(e,int):return visit(e)
        op,a,b=e;return intern(op,visit(a),visit(b))
    def visit(w):
        if w not in cache:
            if w in reps:cache[w]=term(reps[w])
            else:
                op,(a,b)=gs[w-n];cache[w]=intern(op,visit(a),visit(b))
        return cache[w]
    o=visit(out)
    return res,o

def rewrite(n,gs,out,seconds=.3,rounds=6):
    full=(1<<(1<<n))-1
    gs,out=compact(n,gs,out,{})
    target=values(n,gs)[out];end=monotonic()+seconds
    stats=dict(pairs=0,probes=0,accepted=0)
    for _ in range(rounds):
        if monotonic()>=end:break
        vs=values(n,gs);best=len(gs);change=None
        # Consider late cuts first; potentially more dead logic.
        for j,k in reversed(list(combinations(range(n,n+len(gs)),2))):
            if monotonic()>=end:break
            stats['pairs']+=1
            # All four possible pair outputs, evaluated against original output.
            r=[full^(values(n,gs,{j:u*full,k:v*full})[out]^target)
               for u,v in [(0,0),(0,1),(1,0),(1,1)]]
            # Replacements may only depend on signals before both cuts.
            # Keep structural alternatives: same signal value may cost differently.
            es=[(vs[a],a) for a in range(j)]
            for a,b in combinations(range(j),2):
                es.append((vs[a]&vs[b],('and',a,b)))
                es.append((vs[a]|vs[b],('or',a,b)))
            for a,e in es:
                # Given first replacement, rows where second may be 0 or 1.
                no=full^a;z=(no&r[0])|(a&r[2]);o=(no&r[1])|(a&r[3])
                if z|o!=full:continue
                need1=full^z;need0=full^o
                for b,f in es:
                    stats['probes']+=1
                    if (b&need1)!=need1 or b&need0:continue
                    new,no_=compact(n,gs,out,{j:e,k:f})
                    if len(new)<best:
                        if values(n,new)[no_]!=target:raise AssertionError('incorrect joint rewrite')
                        best=len(new);change=new,no_
                if monotonic()>=end:break
        if change is None:break
        gs,out=change;stats['accepted']+=1
    return gs,out,stats
