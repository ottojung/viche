"""Exact local equivalence rewrites of small AND/OR DAGs; no lower-bound claim."""
if __package__:
    from .factoring import replay
else:
    from factoring import replay
from itertools import combinations
import time

def compact(n,gs,out,replacement=None):
    """Rebuild only reachable gates and share structurally identical gates."""
    cache={i:i for i in range(n)}; unique={}; result=[]
    def visit(w):
        if w in cache:return cache[w]
        if replacement and w==replacement[0]:
            expr=replacement[1]
            def term(x):
                if isinstance(x,int):return visit(x)
                op,*args=x
                return intern(op,[term(a) for a in args])
            v=term(expr)
        else:
            op,args=gs[w-n];v=intern(op,[visit(a) for a in args])
        cache[w]=v
        return v
    def intern(op,args):
        if op in ('and','or'):
            if args[0]==args[1]:return args[0]
            args=sorted(args)
        key=op,tuple(args)
        if key not in unique:
            unique[key]=n+len(result);result.append((op,args))
        return unique[key]
    o=visit(out)
    return result,o

def rewrite(n,gs,out,seconds=.3,max_rounds=8):
    full=(1<<(1<<n))-1
    gs,out=compact(n,gs,out)
    start=time.monotonic()
    for _ in range(max_rounds):
        if time.monotonic()-start>=seconds:break
        vals=[sum(1<<x for x in range(1<<n) if x>>i&1) for i in range(n)]
        masks=[0]*n
        for j,(op,args) in enumerate(gs):
            a=args[0]
            if op=='not':v=full^vals[a]
            elif op=='and':v=vals[a]&vals[args[1]]
            else:v=vals[a]|vals[args[1]]
            vals.append(v);mask=1<<j
            for a in args:mask|=masks[a]
            masks.append(mask)
        best=len(gs); change=None
        def outside(w,skip):
            if w<n or w==skip:return 0
            mask=1<<(w-n)
            for a in gs[w-n][1]:mask|=outside(a,skip)
            return mask
        for j in range(n,n+len(gs)):
            if time.monotonic()-start>=seconds:break
            if gs[j-n][0]=='not':continue
            outside_mask=outside(out,j)
            possible=best-outside_mask.bit_count()
            if possible<=1:continue
            goal=vals[j]
            # Aliases and single-gate replacements.
            def consider(expr,mask,added):
                nonlocal best,change
                size=(outside_mask|mask).bit_count()+added
                if size<best:best,change=size,(j,expr)
            for a in range(j):
                if vals[a]==goal:consider(a,masks[a],0)
            pairs=[]
            for a,b in combinations(range(j),2):
                m=masks[a]|masks[b]
                if (outside_mask|m).bit_count()+1>=best:continue
                av,bv=vals[a],vals[b]
                for op,v in (('and',av&bv),('or',av|bv)):
                    if v==goal:consider((op,a,b),m,1)
                    elif (outside_mask|m).bit_count()+2<best:pairs.append((op,a,b,v,m))
            for op,a,b,v,m in pairs:
                if (outside_mask|m).bit_count()+2>=best:continue
                for c in range(j):
                    mask=m|masks[c]
                    if (outside_mask|mask).bit_count()+2>=best:continue
                    if v&vals[c]==goal:consider(('and',(op,a,b),c),mask,2)
                    if v|vals[c]==goal:consider(('or',(op,a,b),c),mask,2)
        if change is None:break
        target=vals[out]
        new,o=compact(n,gs,out,change)
        if len(new)>=len(gs) or not replay(target,n,new,o):
            raise AssertionError('invalid or non-improving local rewrite')
        gs,out=new,o
    return gs,out

