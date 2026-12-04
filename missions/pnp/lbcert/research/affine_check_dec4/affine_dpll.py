"""Bounded parity DPLL and semantic weakening, exact Res(XOR) replay.

Each signed literal represents an equation parity(mask)=sign. The proof
contains only original axioms, exact resolution, and single-premise
semantic weakening. Search is heuristic; every output is replayed over
the whole finite Boolean domain, independent of the search bitsets.
"""
import argparse, collections, itertools, json, random, time
from pathlib import Path

class Problem:
    def __init__(self,pigeons,bits):
        self.p=pigeons;self.b=bits;self.n=pigeons*bits
        assert self.n<=12
        self.full=(1<<(1<<self.n))-1
        self.zeros={}
        for f in range(1,1<<self.n):
            z=sum(1<<a for a in range(1<<self.n) if (f&a).bit_count()%2==0)
            self.zeros[f]=z;self.zeros[-f]=self.full^z
        self.ax=set()
        for i,j in itertools.combinations(range(pigeons),2):
            for h in range(1<<bits):
                # Forbidden collision: equation is false at the colliding code.
                c=frozenset((1 if not h>>k&1 else -1)*(1<<(i*bits+k))
                            for k in range(bits))
                c|=frozenset((1 if not h>>k&1 else -1)*(1<<(j*bits+k))
                             for k in range(bits))
                self.ax.add(c)
        self.ax_order=sorted(self.ax,key=lambda c:tuple(sorted(c)))
        self.ax_region=[self.region(c) for c in self.ax_order]
        self.single=[1<<j for j in range(self.n)]
        self.parity=[(1<<(i*bits+k))|(1<<(j*bits+k)) for i,j in itertools.combinations(range(pigeons),2) for k in range(bits)]
        self.cross=[(1<<i)|(1<<j) for i,j in itertools.combinations(range(self.n),2) if i%bits!=j%bits]
    def region(self,c):
        r=self.full
        for l in c:r&=self.zeros[l]
        return r

class Proof:
    def __init__(self,p):
        self.p=p;self.c=[];self.h=[];self.r=[];self.cones=[];self.index={}
        for a in p.ax_order:self.add(a,None)
    def add(self,c,h):
        c=frozenset(c)
        if c in self.index:return self.index[c]
        i=len(self.c)
        if h is None:assert c in self.p.ax;parents=[]
        elif h[0]=='w':
            j=h[1];assert 0<=j<i and not(self.p.region(c)&~self.r[j]);parents=[j]
        else:
            _,j,k,v=h
            assert 0<=j<i and 0<=k<i and v in self.c[j] and -v in self.c[k]
            assert c==(self.c[j]-{v})|(self.c[k]-{-v});parents=[j,k]
        self.c.append(c);self.h.append(h);self.r.append(self.p.region(c))
        self.cones.append((1<<i)|union(self.cones[j] for j in parents));self.index[c]=i
        return i
    def res(self,i,j,v):
        if v not in self.c[i]:return i
        if -v not in self.c[j]:return j
        return self.add((self.c[i]-{v})|(self.c[j]-{-v}),('r',i,j,v))
    def import_prefix(self,proof,limit):
        mp={}
        for i,(c,h) in enumerate(proof[:limit]):
            if h is None:why=None
            elif h[0]=='w':why=('w',mp[h[1]])
            else:why=('r',mp[h[1]],mp[h[2]],h[3])
            mp[i]=self.add(c,why)
        return mp
    def export(self,i):
        ix=[j for j in range(len(self.c)) if self.cones[i]>>j&1];mp={j:k for k,j in enumerate(ix)};out=[]
        for j in ix:
            h=self.h[j]
            if h is None:why=None
            elif h[0]=='w':why=['w',mp[h[1]]]
            else:why=['r',mp[h[1]],mp[h[2]],h[3]]
            out.append([sorted(self.c[j]),why])
        assert not out[-1][0]
        return out

def union(a):
    z=0
    for x in a:z|=x
    return z

def audit(p,proof):
    """Separate scalar semantics for every weakening; no search bitset reuse."""
    def falsifies(c,a):
        return all(bool((abs(l)&a).bit_count()&1)!=(l>0) for l in c)
    cs=[]
    for i,(ls,h) in enumerate(proof):
        c=frozenset(ls)
        assert all(type(l) is int and 0<abs(l)<1<<p.n for l in c)
        if h is None:assert c in p.ax
        elif h[0]=='w':
            assert len(h)==2 and 0<=h[1]<i
            assert all(not falsifies(c,a) or falsifies(cs[h[1]],a) for a in range(1<<p.n))
        elif h[0]=='r':
            _,j,k,v=h;assert 0<=j<i and 0<=k<i and v in cs[j] and -v in cs[k]
            assert c==(cs[j]-{v})|(cs[k]-{-v})
        else:raise AssertionError(h)
        cs.append(c)
    assert cs and not cs[-1]
    return len(cs)

def ordinary(p,path):
    raw=json.loads(Path(path).read_text())['proof']
    out=[]
    for ls,h in raw:
        c=[(1 if l>0 else -1)*(1<<(abs(l)-1)) for l in ls]
        if h is None:q=None
        else:
            i,j,v=h;q=['r',i,j,(1 if v>0 else -1)*(1<<(abs(v)-1))]
        out.append([c,q])
    audit(p,out);return out

def leaf(pr,path,r,rng,mode):
    pp=frozenset(path)
    # Direct proof lines have no weakening cost; another semantically
    # covering line can be converted to a subset of the decision clause.
    candidates=[]
    for i,(c,rr) in enumerate(zip(pr.c,pr.r)):
        if not(r&~rr):
            direct=c<=pp
            cost=pr.cones[i].bit_count()+(not direct)
            candidates.append((cost+mode*rng.random(),not direct,i))
    if not candidates:return None
    _,need,i=min(candidates)
    if not need:return i
    q=list(path);rng.shuffle(q)
    for l in q[:]:
        t=[v for v in q if v!=l]
        if not (pr.p.region(t)&~pr.r[i]):q=t
    return pr.add(q,('w',i))

def solve(pr,r,path,rng,mode,limit):
    limit[0]-=1
    if limit[0]<0:raise TimeoutError
    hit=leaf(pr,path,r,rng,mode*.4)
    if hit is not None:return hit
    p=pr.p
    # All admissible decision forms split the affine region exactly in half.
    # Mix ordinary and same-bit parity, plus occasional cross-bit forms.
    forms=p.single[:]
    if mode:
        forms+=p.parity
        if mode>=3:forms+=rng.sample(p.cross,min(8,len(p.cross)))
    cand=[]
    for f in forms:
        a=r&p.zeros[f];b=r^a
        if a and b:cand.append((f,a,b))
    assert cand
    rng.shuffle(cand)
    if mode>=2:cand=cand[:min(len(cand),12)]
    # A prospective branch is cheap if already covered by an available
    # small proof, or if it greatly increases coverage by an original axiom.
    # Do not use semantic coverage as an inference except via leaf().
    def rank(q):
        f,a,b=q;size=a.bit_count()
        z=[]
        for s in (a,b):
            ax=max((s&rr).bit_count() for rr in p.ax_region)/size
            cost=min((pr.cones[i].bit_count() for i,rr in enumerate(pr.r) if not(s&~rr)),default=1000)
            z.append(2 if cost<1000 else ax)
        bonus=.07 if f.bit_count()==1 else 0
        return min(z)+.4*max(z)+bonus+rng.random()*(.12+.12*mode)
    f,a,b=max(cand,key=rank)
    if rng.random()<.5:
        i=solve(pr,a,path+(f,),rng,mode,limit)
        if f not in pr.c[i]:return i
        j=solve(pr,b,path+(-f,),rng,mode,limit)
    else:
        j=solve(pr,b,path+(-f,),rng,mode,limit)
        if -f not in pr.c[j]:return j
        i=solve(pr,a,path+(f,),rng,mode,limit)
    return pr.res(i,j,f)

def search(p,baseline,seconds,seed,out):
    rng=random.Random(seed);st=time.monotonic();best=baseline
    if best:audit(p,best)
    tries=collections.Counter();sizes=collections.Counter();weak=collections.Counter()
    while time.monotonic()-st<seconds:
        mode=rng.randrange(4);pr=Proof(p);prefix=0
        if best and rng.random()<.75:
            # Never include the existing empty clause. Explore new suffixes,
            # or retain only low-cost early reusable clauses.
            prefix=rng.randrange(max(0,len(best)-80),len(best))
            pr.import_prefix(best,prefix)
        try:i=solve(pr,p.full,(),rng,mode,[4000])
        except TimeoutError:tries['limit']+=1;continue
        q=pr.export(i);n=audit(p,q);tries[mode]+=1;sizes[n]+=1;weak[sum(h is not None and h[0]=='w' for _,h in q)]+=1
        if best is None or n<len(best):
            best=q;Path(out).write_text(json.dumps(dict(p=p.p,b=p.b,proof=best,length=n,mode=mode,prefix=prefix),indent=2)+'\n')
            print('improved',n,'mode',mode,'prefix',prefix,'seconds',round(time.monotonic()-st,2),'weak',sum(h is not None and h[0]=='w' for _,h in q),flush=True)
        if sum(v for k,v in tries.items() if isinstance(k,int))%20==0:
            print('progress',dict(tries),'best',len(best),'seconds',round(time.monotonic()-st,1),flush=True)
        if len(best)<=127 and p.p==5:break
    print('FINAL',dict(tries),'best',len(best) if best else None,'sizes',sorted(sizes.items()),'weak',sorted(weak.items()),flush=True)
    return best

def controls():
    p=Problem(3,1)
    for i in range(8):
        pr=Proof(p);j=solve(pr,p.full,(),random.Random(i),i%4,[1000]);audit(p,pr.export(j))
    p=Problem(5,2)
    # An axiom forbidding x=y=0, two relevant original variables.
    a=p.ax_order[0];rr=p.region(a)
    for x,y in itertools.combinations(sorted(a),2):
        z=(abs(x)^abs(y))*(1 if (x>0)==(y>0) else -1)
        # Replace a constraint by an equivalent parity constraint.
        c=(a-{y})|{z}
        assert p.region(c)==rr
        pr=Proof(p);pr.add(c,('w',pr.index[a]))
    print('8 end-to-end affine controls passed',flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--test',action='store_true');a.add_argument('--seconds',type=float,default=240);a.add_argument('--seed',type=int,default=20261204);a.add_argument('--baseline');a.add_argument('--out',default='affine-best.json');a=a.parse_args()
    if a.test:controls()
    else:
        p=Problem(5,2);base=ordinary(p,a.baseline) if a.baseline else None
        search(p,base,a.seconds,a.seed,a.out)
