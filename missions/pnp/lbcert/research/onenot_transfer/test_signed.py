"""Independent forward enumeration for small signed circuit controls."""
import itertools
from pathlib import Path
import random
import subprocess
import sys
import time

def masks(n,rows):
    return tuple(sum(((r>>i)&1)<<j for j,r in enumerate(rows)) for i in range(n))

def reference(inputs,full,budget,neg):
    # All computed signals are retained; no liveness or separation pruning.
    # Constants are included, making this reference independently permissive.
    states={(frozenset((*inputs,0,full)),0)}
    results=set().union(*(s for s,b in states))
    for k in range(budget):
        nexts=set(states)
        for s,b in states:
            options={(a&c,b) for a,c in itertools.combinations(s,2)}|{(a|c,b) for a,c in itertools.combinations(s,2)}
            if b<neg:options|={(a^full,b+1) for a in s}
            for v,q in options:
                if v not in s:nexts.add((s|{v},q))
        states=nexts
        results.update(v for s,b in states for v in s)
    return results

def run(binary,inputs,rows,target,g,b,limit=500000,seconds=10,dir=1,projections=()):
    msg=f"{len(inputs)} {rows} {g} {b} {limit} {seconds} {dir} {target:x}\n"+"\n".join(f"{v:x}" for v in inputs)+"\n"
    msg+=str(len(projections))+"\n"+"".join(f"{m:x} {floor}\n" for m,floor in projections)
    q=subprocess.run([binary],input=msg,text=True,capture_output=True,timeout=seconds+3,check=True)
    fields=q.stdout.split()
    return fields[0],{k:int(v) for k,v in (x.split("=") for x in fields[1:])}

def main(binary):
    inputs=masks(3,range(8));checks=0
    for neg in (0,1):
        for g in range(4):
            ref=reference(inputs,255,g,neg)
            for target in range(1,255):
                got,_=run(binary,inputs,8,target,g,neg,100000,2)
                assert got==("found" if target in ref else "none"),(neg,g,target,got)
                checks+=1
            print("complete",neg,g,len(ref),flush=True)
    rng=random.Random(20261129)
    for i in range(40):
        rows=rng.sample(range(16),rng.randrange(4,11))
        inputs=masks(4,rows);full=(1<<len(rows))-1
        target=rng.randrange(1,full);g=rng.randrange(4);b=rng.randrange(2)
        got,_=run(binary,inputs,len(rows),target,g,b,100000,2)
        assert got==("found" if target in reference(inputs,full,g,b) else "none"),(i,rows,target,g,b,got)
        checks+=1
    print("passed",checks)
    # All truth tables with a sound per-projection floor, verified by
    # the independent forward reference, not by the engine under test.
    inputs=masks(3,range(8));full=255;checks=0
    for neg in (0,1):
        maps={}
        for mask in (*inputs,*(full^v for v in inputs)):
            maps[mask]=[reference(tuple(v&mask for v in inputs),mask,k,neg) for k in range(4)]
        for g in range(4):
            ref=reference(inputs,full,g,neg)
            for target in range(1,full):
                p=[]
                for mask,refs in maps.items():
                    t=target&mask
                    if not t or t==mask:continue
                    floor=next((k for k,vals in enumerate(refs) if t in vals),4)
                    p.append((mask,floor))
                got,_=run(binary,inputs,8,target,g,neg,100000,2,projections=p)
                assert got==("found" if target in ref else "none"),(neg,g,target,got,p)
                checks+=1
            print("projection complete",neg,g,flush=True)
    print("projection tests passed",checks)
if __name__=="__main__":main(sys.argv[1])
