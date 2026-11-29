"""Graph-specific sample selection and signed search benchmark."""
import json
from pathlib import Path
import random
import sys
import time
from test_signed import masks,run
from census import parse

def truth(n,edges):
    return [int(any(r>>u&1 and r>>v&1 for u,v in edges)) for r in range(1<<n)]

def rows_for(n,f,seed=1,cap=64):
    # All minimal true and maximal false points, then selected Hamming
    # boundary pairs, then a reproducible random fill.
    rng=random.Random(seed)
    minpos=[r for r,x in enumerate(f) if x and all(not f[r^(1<<i)] for i in range(n) if r>>i&1)]
    maxneg=[r for r,x in enumerate(f) if not x and all(f[r|(1<<i)] for i in range(n) if not r>>i&1)]
    rows=set(minpos+maxneg)
    if len(rows)>cap:
        raise ValueError("boundary too large")
    pairs=[(r,r^(1<<i)) for r,x in enumerate(f) if x for i in range(n) if r>>i&1 and not f[r^(1<<i)]]
    for i in range(n):
        p=[(a,b) for a,b in pairs if a^b==1<<i]
        if p:
            a,b=min(p,key=lambda ab:len(set(ab)-rows))
            if len(rows|{a,b})<=cap:rows|={a,b}
    rng.shuffle(pairs)
    while len(rows)<cap and pairs:
        a,b=pairs.pop()
        if len(rows|{a,b})<=cap:rows|={a,b}
    extra=list(set(range(1<<n))-rows);rng.shuffle(extra)
    rows.update(extra[:cap-len(rows)])
    return sorted(rows)

def main(binary,seed_file,limit):
    data=json.loads(Path(seed_file).read_text())
    for x in data[:limit]:
        e=parse(x['statement']);f=truth(8,e);rows=rows_for(8,f)
        inputs=masks(8,rows);target=sum(f[r]<<i for i,r in enumerate(rows))
        M=x['M']
        for b in (0,1):
            for dir in (0,1):
                t=time.monotonic()
                result,stats=run(binary,inputs,len(rows),target,M-1,b,500000,10,dir)
                print(x['gid'],M,b,dir,result,stats,round(time.monotonic()-t,3),flush=True)
if __name__=="__main__":main(sys.argv[1],sys.argv[2],int(sys.argv[3]))
