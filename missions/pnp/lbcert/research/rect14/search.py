"""Repair a checked 15-rectangle cover using exact residual subproblems.

The bounded searches below only seek witnesses. No unsuccessful query is
claimed to prove that an unrestricted 14-rectangle cover is impossible.
"""
import argparse
from collections import Counter
import itertools
import json
from pathlib import Path
import random
import time
from pysat.card import CardEnc,EncType
from pysat.solvers import Cadical195

def bits(x):
    while x:
        b=x&-x
        yield b.bit_length()-1
        x-=b

def rm(r,c,n):
    return sum(c<<(i*n) for i in bits(r))

def maximal(rows):
    n=len(rows);full=(1<<n)-1
    z=[x^full for x in rows]
    inter={full}
    for c in z:
        inter|={x&c for x in inter}
    inter.discard(0)
    out=[]
    for c in inter:
        r=sum(1<<i for i,x in enumerate(z) if c&x==c)
        if r:out.append((r,c))
    return sorted(set(out))

def audit(rows,cover,bound):
    n=len(rows);full=(1<<n)-1
    return len(cover)<=bound and all(0<a<=full and 0<b<=full for a,b in cover) and all(
        any(a>>i&1 and b>>j&1 for a,b in cover)==(not bool(rows[i]>>j&1))
        for i in range(n) for j in range(n))

def union(seq):
    r=0
    for x in seq:r|=x
    return r

def rotate(x,s,n):
    return ((x<<s)|(x>>(n-s)))&((1<<n)-1)

def rot_box(b,s,n):
    return tuple(rotate(x,s,n) for x in b)

def orbit_catalog(rows,boxes,step=7):
    n=len(rows);order=n//step
    assert all(rotate(rows[i],step,n)==rows[(i+step)%n] for i in range(n))
    cells=[i*n+j for i in range(step) for j in range(n) if not rows[i]>>j&1]
    remain=set(boxes);out=[]
    while remain:
        b=min(remain)
        orbit=sorted({rot_box(b,k*step,n) for k in range(order)})
        assert set(orbit)<=remain
        remain.difference_update(orbit)
        m=union(rm(a,c,n) for a,c in orbit)
        projected=sum(1<<j for j,i in enumerate(cells) if m>>i&1)
        out.append((projected,orbit))
    return out,(1<<len(cells))-1,cells

class Index:
    def __init__(self,masks):
        self.masks=masks;self.all=(1<<len(masks))-1
        buf=[bytearray((len(masks)+7)//8) for _ in range(max(masks).bit_length())]
        for j,m in enumerate(masks):
            for i in bits(m):buf[i][j//8]|=1<<(j%8)
        self.index=[int.from_bytes(x,"little") for x in buf]
    def two(self,u):
        if not u:return []
        p=self.covering(u)
        if p:return [(p&-p).bit_length()-1]
        pivot=min(bits(u),key=lambda i:self.index[i].bit_count())
        seen=set()
        for j in bits(self.index[pivot]):
            r=u&~self.masks[j]
            if r in seen:continue
            seen.add(r)
            q=self.covering(r)
            if q:return [j,(q&-q).bit_length()-1]
        return None
    def covering(self,u):
        if not u:return self.all
        p=self.all
        for i in bits(u):
            p&=self.index[i]
            if not p:break
        return p

def simple_orbit_repair(rows,seed,orbits,target,cells,deep=False):
    n=len(rows);orig=[];remain=set(map(tuple,seed))
    while remain:
        b=min(remain);o=sorted({rot_box(b,i*7,n) for i in range(3)})
        assert set(o)<=remain
        remain.difference_update(o)
        m=union(rm(a,c,n) for a,c in o)
        orig.append((sum(1<<j for j,i in enumerate(cells) if m>>i&1),o))
    triple=[(m,o) for m,o in orbits if len(o)==3]
    fixed=[(m,o) for m,o in orbits if len(o)==1]
    index=Index([m for m,o in triple])
    fixed_pairs=[(union(x[0] for x in q),sum((x[1] for x in q),[]))
                 for k in range(3) for q in itertools.combinations(fixed,k)]
    checks=0
    for keep in ((4,3,2) if deep else (4,3)):
        for q in itertools.combinations(orig,keep):
            residual=target&~union(m for m,o in q)
            for f,fo in fixed_pairs:
                u=residual&~f;checks+=1
                if not u:
                    return sum((o for m,o in q),[])+fo,checks
                if keep==3:
                    v=index.covering(u)
                    if v:
                        i=(v&-v).bit_length()-1
                        return sum((o for m,o in q),[])+fo+triple[i][1],checks
                if keep==2:
                    pair=index.two(u)
                    if pair is not None:
                        return sum((o for m,o in q),[])+fo+sum((triple[i][1] for i in pair),[]),checks
        print("orbit keep",keep,"checks",checks,flush=True)
    return None,checks

def cardinal(candidates,limit,top):
    if len(candidates)<=limit:return [],top
    enc=CardEnc.atmost(candidates,bound=limit,top_id=top,encoding=EncType.seqcounter)
    return enc.clauses,enc.nv

def solve(masks,residual,groups,budget,phases=()):
    if not residual:return True,[]
    if not masks:return False,None
    cells={i:[] for i in bits(residual)}
    for j,m in enumerate(masks,1):
        for i in bits(m&residual):cells[i].append(j)
    if any(not x for x in cells.values()):return False,None
    clauses=list(cells.values());top=len(masks)
    for ls,k in groups:
        c,top=cardinal(ls,k,top);clauses+=c
    with Cadical195(bootstrap_with=clauses) as s:
        if phases:s.set_phases(list(phases))
        s.conf_budget(budget)
        answer=s.solve_limited()
        if answer is True:
            selected=[i-1 for i in s.get_model() if 1<=i<=len(masks)]
            if union(masks[i] for i in selected)&residual!=residual:
                raise ValueError("SAT result failed independent cover test")
            return True,selected
        return answer,None

def nondominated(masks):
    """Discard strict subsets among distinct projected masks."""
    if not masks:return []
    ix=Index(masks)
    return [m for j,m in enumerate(masks) if not ix.covering(m)&~(1<<j)]

def local_repair(rows,seed,boxes,seconds,rng,min_drop=2):
    n=len(rows);target=union(rm(a,c,n) for a,c in seed)
    masks=[rm(a,c,n) for a,c in boxes]
    base=[rm(a,c,n) for a,c in seed]
    idx=Index(masks)
    checks=Counter()
    deadline=time.monotonic()+seconds
    for k in range(min_drop,11):
        drops=list(itertools.combinations(range(15),k));rng.shuffle(drops)
        if k>=4:drops=drops[:max(10,70//(k-2))]
        for drop in drops:
            if time.monotonic()>deadline:return None,checks
            keep=[b for j,b in enumerate(seed) if j not in drop]
            u=target&~union(base[j] for j in range(15) if j not in drop)
            if not u:return keep,checks
            p=idx.covering(u)
            if p:return keep+[boxes[(p&-p).bit_length()-1]],checks
            if k==2:checks[(k,"no-one")]+=1;continue
            if k==3:
                pair=idx.two(u)
                checks[(k,str(pair is not None))]+=1
                if pair is not None:
                    cover=keep+[boxes[j] for j in pair]
                    assert audit(rows,cover,14)
                    return cover,checks
                continue
            # Deduplicate candidate coverage on exactly the uncovered cells.
            project={}
            for j,m in enumerate(masks):
                r=m&u
                if r:project.setdefault(r,j)
            proj=nondominated(list(project))
            status,sol=solve(proj,u,[(list(range(1,len(proj)+1)),k-1)],3000)
            checks[(k,str(status))]+=1
            if sol is not None:
                cover=keep+[boxes[project[proj[j]]] for j in sol]
                if not audit(rows,cover,14):raise ValueError("residual result failed audit")
                return cover,checks
        print("drop",k,"counts",[(str(a),b) for a,b in checks.items() if a[0]==k],flush=True)
    return None,checks

def main():
    p=argparse.ArgumentParser()
    p.add_argument("seed",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--mode",choices=["orbit","orbit-deep","local"],required=True)
    p.add_argument("--seconds",type=int,default=180)
    p.add_argument("--rng",type=int,default=20261129)
    p.add_argument("--min-drop",type=int,choices=range(2,11),default=2)
    a=p.parse_args()
    d=json.loads(a.seed.read_text());rows=d["rows"];seed=list(map(tuple,d["cover"]))
    assert len(rows)==21 and len(seed)==15 and audit(rows,seed,15)
    boxes=maximal(rows)
    print("maximal rectangles",len(boxes),flush=True)
    if a.mode.startswith("orbit"):
        orbits,target,cells=orbit_catalog(rows,boxes)
        print("orbits",Counter(len(o) for m,o in orbits),"cells",len(cells),flush=True)
        cover,checks=simple_orbit_repair(rows,seed,orbits,target,cells,a.mode=="orbit-deep")
        print("local orbit checks",checks,"found",bool(cover),flush=True)
        if not cover and a.mode=="orbit":
            by={}
            for m,o in orbits:
                if m not in by or len(o)<len(by[m]):by[m]=o
            masks=list(by);fixed=[j for j,m in enumerate(masks,1) if len(by[m])==1]
            triples=[j for j,m in enumerate(masks,1) if len(by[m])==3]
            print("dedup",len(masks),"fixed",len(fixed),flush=True)
            status,sol=solve(masks,target,[(fixed,2),(triples,4)],40000)
            print("symmetric 4 triples + 2 fixed",status,flush=True)
            cover=sum((by[masks[j]] for j in sol),[]) if sol is not None else None
            checks={"local_orbit":checks,"status":status}
    else:
        cover,checks=local_repair(rows,seed,boxes,a.seconds,random.Random(a.rng),a.min_drop)
        checks={str(k):v for k,v in checks.items()}
    if cover is not None:
        assert audit(rows,cover,14)
        print("AUDITED",len(cover),flush=True)
    a.out.write_text(json.dumps({"mode":a.mode,"checks":checks,"cover":cover},indent=2)+"\n")
if __name__=="__main__":main()
