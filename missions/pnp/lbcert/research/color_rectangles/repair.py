"""Exact residual repair of a partial rectangle cover, bounded by time/conflicts."""
import argparse,collections,itertools,json,random,time
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"rect14"))
from search import bits,rm,maximal,union,Index,nondominated,solve,audit

def run(rows,seed,seconds=220):
    n=len(rows)
    target=sum(((1<<n)-1^r)<<(i*n) for i,r in enumerate(rows))
    base=[rm(a,c,n) for a,c in seed]
    assert all(m and not m&~target for m in base)
    boxes=maximal(rows); masks=[rm(a,c,n) for a,c in boxes]
    ix=Index(masks);deadline=time.monotonic()+seconds
    rng=random.Random(713);counts=collections.Counter()
    missing=target&~union(base)
    print("initial missing",missing.bit_count(),"cells",list(bits(missing)),flush=True)
    for k in range(1,7):
        drops=list(itertools.combinations(range(len(seed)),k));rng.shuffle(drops)
        if k>=4:drops=drops[:60]
        for drop in drops:
            if time.monotonic()>deadline:return dict(missing=missing.bit_count(),counts=dict(counts),cover=None)
            keep=[b for j,b in enumerate(seed) if j not in drop]
            u=target&~union(base[j] for j in range(len(seed)) if j not in drop)
            if k==1:
                hit=ix.covering(u);solution=[(hit&-hit).bit_length()-1] if hit else None
                status=solution is not None
            elif k==2:
                solution=ix.two(u);status=solution is not None
            else:
                project={}
                for j,m in enumerate(masks):
                    a=m&u
                    if a:project.setdefault(a,j)
                proj=nondominated(list(project))
                status,sol=solve(proj,u,[(list(range(1,len(proj)+1)),k)],3000)
                solution=None if sol is None else [project[proj[j]] for j in sol]
            counts[f"{k}:{status}"]+=1
            if solution is not None:
                cover=keep+[boxes[j] for j in solution]
                assert audit(rows,cover,len(seed))
                return dict(missing=missing.bit_count(),counts=dict(counts),cover=cover)
            if sum(counts.values())%25==0:print(dict(counts),flush=True)
        print("completed drop",k,dict(counts),flush=True)
    return dict(missing=missing.bit_count(),counts=dict(counts),cover=None)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("input");p.add_argument("output");p.add_argument("--seconds",type=int,default=220)
    a=p.parse_args();d=json.loads(Path(a.input).read_text());r=run(d["rows"],d["cover"],a.seconds)
    print(r,flush=True);Path(a.output).write_text(json.dumps(r,indent=2)+"\n")
