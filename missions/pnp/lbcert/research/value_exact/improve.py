"""Improve audited upper bounds on one-gate-away exact-value leads."""
import argparse
import collections
import json
from pathlib import Path
import random
import sys
import time
from census import FULL
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"onenot"))
import monotone_witness as mw
import dontcare
import onenot

def improve(row,seconds):
    t=row["table"];k=row["lower"]
    inc=all(not(t>>x&1) or t>>(x|1<<i)&1 for x in range(64) for i in range(6))
    mask=t if inc else FULL^t
    bits=[mask>>x&1 for x in range(64)]
    k-=int(not inc)
    deadline=time.monotonic()+seconds
    best=None
    def audit(w):
        nonlocal best
        if w is None:return
        if not all(onenot.evaluate(6,w,x)==bits[x] for x in range(64)):
            raise ValueError("witness replay failed")
        if best is None or len(w)<len(best):best=w
    for width in (3,8,16):
        left=deadline-time.monotonic()
        if left<.2:break
        audit(mw.synthesize(6,bits,width=width,budget=min(1.2,left),decompose=True))
        if best and len(best)<=k:return best,"constructive"
        if best:
            audit(dontcare.compress(6,best,bits,budget=min(.5,max(0,deadline-time.monotonic())),
                                    target_size=k))
            if len(best)<=k:return best,"care"
    left=deadline-time.monotonic()
    if left>1:
        pairs=onenot.critical_pairs(6,bits)
        sample=sorted({x for p in pairs for x in p})
        st,_,w=onenot.cegar(6,k,bits,True,sample,random.Random(t),timeout=left)
        if st is True:
            audit(w)
            if len(best)<=k:return best,"SAT"
        return best,"UNSAT mono" if st is False else "UNKNOWN"
    return best,"budget"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("input",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--seconds",type=float,default=6)
    a=p.parse_args();d=json.loads(a.input.read_text())
    results=[]
    for r in d["rows"]:
        if r["upper"] is None or r["upper"]!=r["lower"]+1:continue
        t=time.monotonic()
        w,method=improve(r,a.seconds)
        inc=all(not(r["table"]>>x&1) or r["table"]>>(x|1<<i)&1 for x in range(64) for i in range(6))
        size=len(w)+int(not inc) if w else None
        q=dict(gid=r["gid"],method=method,size=size,seconds=round(time.monotonic()-t,3))
        if size is not None and size<=r["lower"]:
            assert size==r["lower"]
            q["witness"]=w;q["increasing"]=inc
            r["upper"]=size;r["improved_witness"]=w;r["increasing"]=inc
        results.append(q)
        print(q["gid"],method,size,"target",r["lower"],"time",q["seconds"],flush=True)
        d["improvement_results"]=results
        a.output.write_text(json.dumps(d,indent=2)+"\n")
    print("summary",collections.Counter(x["method"] for x in results),flush=True)
if __name__=="__main__":main()
