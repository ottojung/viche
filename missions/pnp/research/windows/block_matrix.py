"""One-hot matrix synthesis through blockwise bicliques and shared union gates.
Bounded independent constructive experiment, no solver/desk/Lean mutations.
"""
import argparse,collections,itertools,json,random,re,time
from pathlib import Path
import signed_care as sc

def transpose(rows):
    n=len(rows)
    return [sum((rows[i]>>j&1)<<i for i in range(n)) for j in range(n)]

def groups(rows,order,width):
    # In every column block, group rows by their exact nonempty neighborhood.
    out=[]
    for j in range(0,len(order),width):
        block=sum(1<<q for q in order[j:j+width]);classes={}
        for i,row in enumerate(rows):
            s=row&block
            if s:classes[s]=classes.get(s,0)|(1<<i)
        out.extend((r,s) for s,r in classes.items())
    return out

def cover(rows,order,width,method):
    if method=='row':return [(1<<i,r) for i,r in enumerate(rows) if r]
    if method=='group':return groups(rows,order,width)
    # Within each block, allow rectangles defined by maximal column
    # neighborhoods. Greedily cover uncovered cells by the largest gain.
    result=[]
    for j in range(0,len(order),width):
        cols=order[j:j+width];opts=[]
        for code in range(1,1<<len(cols)):
            b=sum(1<<c for k,c in enumerate(cols) if code>>k&1)
            a=sum(1<<i for i,r in enumerate(rows) if r&b==b)
            if a:opts.append((a,b))
        need=[r&sum(1<<q for q in cols) for r in rows]
        while any(need):
            def score(ab):
                a,b=ab
                gain=sum((need[i]&b).bit_count() for i in sc.bits(a))
                return gain/(a.bit_count()+b.bit_count()+1),gain
            a,b=max(opts,key=score)
            if score((a,b))[1]==0:raise AssertionError('uncovered')
            result.append((a,b))
            for i in sc.bits(a):need[i]&=~b
    return result

def synth(rows,rects,rng,noise=0):
    n=len(rows);g=[];v=sc.matrix_inputs(n);known={t:i for i,t in enumerate(v)}
    full=(1<<(n*n))-1
    def add(op,a,b):
        z=sc.action(op,v[a],v[b],full)
        if z in known:return known[z]
        i=len(v);g.append((op,a,b));v.append(z);known[z]=i;return i
    terms=[]
    for a,b in rects:terms.extend([set(sc.bits(a)),{n+i for i in sc.bits(b)}])
    # Pair CSE over both row and column unions (cross-bank pairs never occur).
    # Duplicate term sets share all gates.
    sets=[set(x) for x in {tuple(sorted(s)) for s in terms}]
    original={tuple(sorted(s)):i for i,s in enumerate(sets)}
    counts=collections.Counter()
    for s in sets:
        counts.update(itertools.combinations(sorted(s),2))
    members=collections.defaultdict(set)
    for i,s in enumerate(sets):
        for a in s:members[a].add(i)
    # Counter updates only affected sets. Discard stale zero-count pairs.
    while counts:
        best=counts.most_common(12)
        pair,score=max(best,key=lambda kv:kv[1]+noise*rng.random())
        if score<2:break
        a,b=pair;z=add(1,a,b)
        affected=list(members[a]&members[b])
        if not affected:counts.pop(pair,None);continue
        for i in affected:
            s=sets[i]
            for q in s:
                if q!=a:counts[tuple(sorted((a,q))) ]-=1
                if q!=b and q!=a:counts[tuple(sorted((b,q))) ]-=1
            members[a].discard(i);members[b].discard(i)
            s.remove(a);s.remove(b)
            if z not in s:
                for q in s:counts[tuple(sorted((z,q)))]+=1
                s.add(z);members[z].add(i)
        # Avoid unbounded table of dead pairs.
        if len(g)%32==0:counts=+counts
    def orset(s):
        s=sorted(s)
        if not s:raise ValueError('empty')
        x=s[0]
        for q in s[1:]:x=add(1,x,q)
        return x
    outputs=[orset(s) for s in sets]
    gates=[add(0,outputs[original[tuple(sorted(terms[i]))]],outputs[original[tuple(sorted(terms[i+1]))]]) for i in range(0,len(terms),2)]
    o=orset(gates)
    # Gates already have canonical semantics and earlier operands. Retain
    # reachable gates in topological order, without recursively descending a
    # potentially thousand-gate OR chain.
    live=sc.cones(2*n,g)[o];ids={i:i for i in range(2*n)};out=[]
    for j in sc.bits(live):
        op,a,b=g[j];ids[2*n+j]=2*n+len(out);out.append((op,ids[a],ids[b]))
    return out,ids[o]

def run(rows,seconds,seed,output):
    rng=random.Random(seed);end=time.monotonic()+seconds;n=len(rows)
    target=sum(x<<(i*n) for i,x in enumerate(rows));full=(1<<(n*n))-1
    history=[];best=None
    def attempt(r,rev,width,order,method,negative):
        nonlocal best
        rects=cover(r,order,width,method)
        g,o=synth(r,rects,rng,.35)
        if rev:
            # Swap the two banks, leaving gate indices untouched.
            def swap(x):return x+n if x<n else x-n if x<2*n else x
            g=[(op,swap(a),swap(b)) for op,a,b in g];o=swap(o)
        if negative:g.append((2,o,o));o=2*n+len(g)-1
        assert sc.evaluate(sc.matrix_inputs(n),g,full)[o]==target
        history.append(dict(rev=rev,width=width,method=method,negative=negative,rectangles=len(rects),cost=len(g)))
        if best is None or len(g)<best['cost']:
            best=dict(cost=len(g),gates=g,output=o,**{k:v for k,v in history[-1].items() if k!='cost'})
            print('best',best['cost'],history[-1],flush=True)
            output.write_text(json.dumps(dict(best=best,history=history,rows=rows))+'\n')
    # First measure basic deterministic decompositions, then shuffled blocks.
    trials=0
    while time.monotonic()<end:
        for rev in (False,True):
            for negative in (False,True):
                r=transpose(rows) if rev else rows
                if negative:r=[((1<<n)-1)^x for x in r]
                if trials==0:plans=[('row',n)]+[('group',k) for k in (3,4,5,6,8) if k<=n]
                else:plans=[(rng.choice(('group','greedy')),rng.choice((3,4,5,6,7)))]
                for method,w in plans:
                    if time.monotonic()>=end:break
                    order=list(range(n))
                    if trials:rng.shuffle(order)
                    attempt(r,rev,w,order,method,negative)
        trials+=1
    output.write_text(json.dumps(dict(best=best,history=history,rows=rows))+'\n')
    print('final',best['cost'],len(history),flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('catalogue',type=Path);p.add_argument('gid');p.add_argument('output',type=Path);p.add_argument('--seconds',type=float,default=90);p.add_argument('--seed',type=int,default=57)
    a=p.parse_args();row=next(x for x in json.loads(a.catalogue.read_text()) if x['id']==a.gid)
    vals=re.search(r'\(\(\[(0x[0-9a-f, x]+)\] : List ℕ\)',row['statement'])
    rows=[int(x.strip(),16) for x in vals[1].split(',')]
    run(rows,a.seconds,a.seed,a.output)
if __name__=='__main__':main()
