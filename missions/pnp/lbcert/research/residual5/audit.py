"""Independent exact-key memoized Python screen, not a Lean receipt."""
import argparse,collections,itertools,json,time
from pathlib import Path
from missions.pnp.lbcert.research.residual5.library import check_base

def exclude(row,seconds=5,limit=150000):
    check_base(row)
    pairs=row['pairs'];P=len(pairs);low=(1<<P)-1;mask=(1<<(2*P))-1
    xs=[a for a,z in pairs]+[z for a,z in pairs]
    def canon(w):return min(w,w^mask)
    goal=canon(low)
    inp=sorted({canon(sum(((x>>i)&1)<<j for j,x in enumerate(xs))) for i in range(5)}-{0})
    def cuts(ws):
        c=0
        for w in ws:c|=w^(w>>P)
        return c&low==low
    memo=set();count=0;end=time.monotonic()+seconds
    def search(ws,k):
        nonlocal count
        if goal in ws:return True
        if k<=0 or len(ws)>k+1 or not cuts(ws):return False
        key=(ws,k)
        if key in memo:return False
        count+=1
        if count>limit or time.monotonic()>=end:raise TimeoutError
        for a,b in itertools.combinations(ws,2):
            rest=set(ws)-{a,b}
            zs={canon(a&b),canon(a|b),canon(a&(b^mask)),canon(b&(a^mask))}-set(ws)-{0}
            for z in zs:
                for keep in ((),(a,),(b,),(a,b)):
                    child=tuple(sorted(rest|set(keep)|{z}))
                    if search(child,k-1):return True
        memo.add(key);return False
    k=row['bound']-1
    try:
        found=any(search(ws,k) for i in range(1,min(k+1,len(inp))+1)
                  for ws in itertools.combinations(inp,i))
        status='found' if found else 'none'
    except TimeoutError:status='limit'
    return dict(table=row['table'],bound=row['bound'],status=status,states=count)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    rows=json.loads((Path(__file__).with_name('bases.json')).read_text())
    out=[]
    for row in rows:
        r=exclude(row);out.append(r);print(r,flush=True)
        a.output.write_text(json.dumps(out,indent=2)+'\n')
    print(collections.Counter(x['status'] for x in out))
if __name__=='__main__':main()
