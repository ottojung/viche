"""Independent circuit restriction checks including NOT gates and sharing."""
import itertools,random,json
from pathlib import Path
def cone(w,n):
    g,o=w;seen=set();stack=[o]
    while stack:
        a=stack.pop()
        if a in seen:continue
        seen.add(a)
        if n<=a<n+len(g):stack.extend(g[a-n][1])
    return seen
def replay(n,m,w):
    g,o=w;t=0
    for i in range(n):
        for j in range(m):
            x=[int(i==r) for r in range(n)]+[int(j==c) for c in range(m)]
            for op,args in g:
                assert len(args)<=2 and all(0<=a<len(x) for a in args)
                if op=='not':assert len(args)==1
                x.append(int(not x[args[0]]) if op=='not' else int(all(x[a] for a in args)) if op=='and' else int(any(x[a] for a in args)))
            t|=x[o]<<(i*m+j)
    return t
def restrict(n,m,w,rr,cc):
    g,o=w;used=cone(w,n+m);ni=len(rr)+len(cc);keep=list(rr)+[n+j for j in cc]
    vals={i:keep.index(i) if i in keep else -1 for i in range(n+m)};out=[]
    for i,(op,args) in enumerate(g):
        v=n+m+i
        if v not in used:continue
        a=[vals[j] for j in args]
        if op=='not':
            if a[0] in (-1,-2):q=-3-a[0]
            else:q=ni+len(out);out.append((op,a))
        else:
            neutral=-2 if op=='and' else -1;absorbing=-1 if op=='and' else -2
            if absorbing in a:q=absorbing
            else:
                a=sorted(set(j for j in a if j!=neutral))
                if not a:q=neutral
                elif len(a)==1:q=a[0]
                else:q=ni+len(out);out.append((op,a))
        vals[v]=q
    if vals[o]<0:return None
    live=cone((out,vals[o]),ni);vmap={i:i for i in range(ni)};g2=[]
    for i,(op,a) in enumerate(out):
        if ni+i in live:vmap[ni+i]=ni+len(g2);g2.append((op,[vmap[j] for j in a]))
    return g2,vmap[vals[o]]
def check(n,m,w,rr,cc):
    t=replay(n,m,w)
    u=sum((t>>(i*m+j)&1)<<(a*len(cc)+b) for a,i in enumerate(rr) for b,j in enumerate(cc))
    if not 0<u<(1<<(len(rr)*len(cc)))-1:return None
    used=cone(w,n+m);keep=set(rr)|{n+j for j in cc}
    saved=len({i for i in used if i<n+m}-keep)
    r=restrict(n,m,w,rr,cc)
    assert r is not None and replay(len(rr),len(cc),r)==u
    assert len(r[0])+saved<=len(w[0]),(w,r,rr,cc,saved)
    assert sum(op=='not' for op,_ in r[0])<=sum(op=='not' for op,_ in w[0])
    return saved,len(w[0])-len(r[0])
def main():
    rng=random.Random(6631);tested=0;not_tested=0;strict=0
    for n,m in [(2,2),(2,3),(3,3),(6,6)]:
        for _ in range(2500):
            k=rng.randrange(1,19);g=[]
            for j in range(k):
                op=rng.choices(['and','or','not'],[4,4,2])[0]
                a=[rng.randrange(n+m+j) for _ in range(1 if op=='not' else rng.choices([0,1,2],[1,2,20])[0])]
                g.append((op,a))
            w=g,n+m+k-1
            rr=sorted(rng.sample(range(n),rng.randrange(1,n+1)));cc=sorted(rng.sample(range(m),rng.randrange(1,m+1)))
            r=check(n,m,w,rr,cc)
            if r is not None:tested+=1;not_tested+=any(op=='not' for op,_ in g);strict+=r[1]>r[0]
    print('random controls',tested,'containing NOT',not_tested,'strict savings',strict,flush=True)
    # All produced constructive 6x6 witnesses, all 4x4 restrictions.
    rows=json.load(open('care-results.json'));c=0
    for x in rows:
        if not x['witness']:continue
        for rr in itertools.combinations(range(6),4):
            for cc in itertools.combinations(range(6),4):
                if check(6,6,x['witness'],rr,cc) is not None:c+=1
    print('actual witness restrictions',c,flush=True)
    Path('restriction-controls.json').write_text(json.dumps(dict(random=tested,containing_not=not_tested,strict=strict,actual=c),indent=2)+'\n')
if __name__=='__main__':main()
