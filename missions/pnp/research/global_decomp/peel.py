"""Alternating rectangle decision lists on one-hot row/column promises.

Every accepted rule is pure on the residual care. Removed cells are don't
cares for later rules. Reverse replay produces a legal AND/OR/NOT circuit.
No desk, formal checker, or publication access.
"""
import argparse,collections,itertools,json,math,random,re,time
from pathlib import Path
import signed_care as sc

def transpose(rows,n):
    a=[0]*n
    for i,r in enumerate(rows):
        for j in sc.bits(r):a[j]|=1<<i
    return a

def rectangle_masks(pos,neg,n,rng,large=180):
    """Enumerate candidate closed rectangles in complement of forbidden."""
    full=(1<<n)-1;out=set()
    active=[i for i in range(n) if pos[i]]
    if n<=8:
        seeds=range(1,1<<n)
    else:
        seeds=[1<<i for i in active]
        seeds.extend((1<<i)|(1<<j) for i,j in itertools.combinations(active,2))
        if len(seeds)>large:
            seeds=seeds[:len(active)]+rng.sample(seeds[len(active):],min(large,len(seeds)-len(active)))
        seeds+= [sum(1<<i for i in rng.sample(active,min(len(active),rng.choice((3,4,5,8))))) for _ in range(large//3)] if active else []
    allowed=[full^x for x in neg]
    for r in seeds:
        c=full
        for i in sc.bits(r):c&=allowed[i]
        if not c:continue
        # Expand all compatible rows, but include the short original seed as
        # well: smaller unions can be cheaper than a maximal rectangle.
        ext=sum(1<<i for i in active if c&neg[i]==0 and c&pos[i])
        if not ext:continue
        for a in (r,ext):
            use=0
            for i in sc.bits(a):use|=pos[i]&c
            if use:
                out.add((a,use));out.add((a,c))
    return out

def plan(rows,rng,mode='both',noise=.5,large=180):
    n=len(rows);full=(1<<n)-1
    pos=list(rows);neg=[full^x for x in rows];rules=[];masks={0:set(),1:set()}
    def price(x,bank):
        if x==full:return 0
        opts=[x]
        # Complement bank masks are also valid options; cost model includes
        # inversion for signed constructions, later exact gate count decides.
        if mode=='both':opts.append(full^x)
        best=x.bit_count()-1
        for i,a in enumerate(opts):
            if not a:continue
            best=min(best,a.bit_count()-1+i)
            for b in masks[bank]:
                if a&b==b:best=min(best,(a^b).bit_count()+i)
        return max(0,best)
    while any(pos) and any(neg):
        best=None;score=-1
        for bit in (1,0):
            yes,no=(pos,neg) if bit else (neg,pos)
            candidates=rectangle_masks(yes,no,n,rng,large)
            candidates.update((b,a) for a,b in rectangle_masks(transpose(yes,n),transpose(no,n),n,rng,large))
            for a,b in candidates:
                gain=sum((yes[i]&b).bit_count() for i in sc.bits(a))
                if not gain:continue
                # Negated rectangle can use complementary bank unions without
                # NOT under the one-hot promise; choose cheaper estimate.
                cost=price(a,0)+price(b,1)+1
                if bit==0:
                    alt=price(full^a,0)+price(full^b,1)+1
                    cost=min(cost+1,alt)
                value=gain/(1+cost)**rng.uniform(.85,1.15)
                value*=math.exp(noise*rng.uniform(-1,1))
                if value>score:best=(bit,a,b);score=value
        if best is None:raise AssertionError('no pure candidate')
        bit,a,b=best;rules.append(best);masks[0].add(a);masks[1].add(b)
        for i in sc.bits(a):
            pos[i]&=~b;neg[i]&=~b
    return rules,int(any(pos))

def make(rows,rules,base,rng,monotone=False):
    n=len(rows);full=(1<<n)-1;domain=(1<<(n*n))-1;inp=sc.matrix_inputs(n)
    # Choose literal bank union or its complement. For each rule, select
    # either rectangle or De Morgan representation with one-hot complements.
    desc=[]
    def cost(x):return max(0,x.bit_count()-1)
    for bit,a,b in rules:
        if bit:desc.append((bit,a,b,False))
        else:
            if monotone or (cost(full^a)+cost(full^b)<=cost(a)+cost(b)+rng.choice((0,1,2))):
                desc.append((bit,full^a,full^b,True))
            else:desc.append((bit,a,b,False))
    # Strip rules that are redundant given final constant (trailing same bit).
    while desc and desc[-1][0]==base:desc.pop()
    # No constant gate needed for a nonconstant matrix. Whole-bank masks
    # are constant true on the promise; zero masks are false.
    g=[];v=inp.copy();known={x:i for i,x in enumerate(v)}
    def add(op,a,b):
        z=sc.action(op,v[a],v[b],domain)
        if z in known:return known[z]
        j=len(v);g.append((op,a,b));v.append(z);known[z]=j;return j
    def join(op,ls):
        z=ls[0]
        for a in ls[1:]:z=add(op,z,a)
        return z
    terms={}
    for _,a,b,_ in desc:
        for bank,m in ((0,a),(1,b)):
            if m in (0,full):continue
            inv=not monotone and m.bit_count()>n/2+rng.choice((0,1,2))
            sub=full^m if inv else m
            terms[bank,m]=(set(i+bank*n for i in sc.bits(sub)),inv)
    sets=[s for s,_ in terms.values()]
    # Shared two-input OR subexpressions, globally across all rule masks.
    while True:
        c=collections.Counter(ab for s in sets for ab in itertools.combinations(sorted(s),2))
        opt=[(ab,k) for ab,k in c.items() if k>1]
        if not opt:break
        (a,b),_=max(opt,key=lambda x:x[1]+rng.random()*.65)
        z=add(1,a,b)
        for s in sets:
            if a in s and b in s:s.difference_update((a,b));s.add(z)
    wires={}
    for key,(s,inv) in terms.items():
        z=join(1,sorted(s));wires[key]=add(2,z,z) if inv else z
    def bank(k,m):
        if m==full:return True
        if m==0:return False
        return wires[k,m]
    def combine(op,a,b):
        if type(a)==bool:
            if op==0:return b if a else False
            return True if a else b
        if type(b)==bool:return combine(op,b,a)
        return add(op,a,b)
    x=bool(base)
    for bit,a,b,dual in reversed(desc):
        z=combine(1 if dual else 0,bank(0,a),bank(1,b))
        if not bit and not dual:
            z=not z if type(z)==bool else add(2,z,z)
        x=combine(1 if bit else 0,z,x)
    if type(x)==bool:raise ValueError('constant target unsupported')
    # Exact replay then iterative reachable cleanup.
    assert v[x]==sum(r<<(i*n) for i,r in enumerate(rows))
    live=sc.cones(2*n,g)[x];ids={i:i for i in range(2*n)};out=[]
    for j in sc.bits(live):
        op,a,b=g[j];ids[2*n+j]=2*n+len(out);out.append((op,ids[a],ids[b] if op!=2 else ids[a]))
    return out,ids[x]

def run(rows,seconds,rng,out,monotone=False):
    end=time.monotonic()+seconds;n=len(rows);best=None;history=[];trials=0
    while time.monotonic()<end:
        r,b=plan(rows,rng,'mono' if monotone else 'both',rng.choice((.1,.3,.6,1.0)),large=60 if n>=64 else 180)
        g,o=make(rows,r,b,rng,monotone)
        trials+=1;history.append(len(g))
        if best is None or len(g)<best['cost']:
            best=dict(cost=len(g),gates=g,output=o,rules=r,base=b)
            print('best',len(g),'rules',len(r),'trial',trials,flush=True)
            out.write_text(json.dumps(dict(best=best,rows=rows,history=history,trials=trials,monotone=monotone))+'\n')
    out.write_text(json.dumps(dict(best=best,rows=rows,history=history,trials=trials,monotone=monotone))+'\n')
    print('final',best['cost'],trials,flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('catalogue',type=Path);p.add_argument('gid');p.add_argument('output',type=Path);p.add_argument('--seconds',type=float,default=120);p.add_argument('--seed',type=int,default=113);p.add_argument('--monotone',action='store_true')
    a=p.parse_args();q=next(x for x in json.loads(a.catalogue.read_text()) if x['id']==a.gid)
    m=re.search(r'\(\(\[(0x[0-9a-f, x]+)\] : List ℕ\)',q['statement'])
    if m:rows=[int(x.strip(),16) for x in m[1].split(',')]
    elif a.gid=='L-meta-18820':rows=[65535^(1<<i) for i in range(16)]
    elif a.gid=='L-meta-19222':rows=[(15<<(4*(i//4)))^(1<<i) for i in range(16)]
    elif a.gid=='L-meta-25655':rows=[31^(1<<i)^(1<<((i+1)%5)) for i in range(5)]
    else:
        n,t=map(int,re.search(r'Fin (\d+)\).*?Nat.testBit (\d+)',q['statement'],re.S).groups())
        rows=[(t>>(i*n))&((1<<n)-1) for i in range(n)]
    run(rows,a.seconds,random.Random(a.seed),a.output,a.monotone)
if __name__=='__main__':main()
