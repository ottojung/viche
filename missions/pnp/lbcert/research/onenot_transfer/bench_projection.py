"""Compute exact-sample cofactor floors before passing them to signed search."""
import json
from pathlib import Path
import sys
import time
from census import parse
from bench_signed import truth,rows_for
from test_signed import masks,run

def compress(v,m):
    o=0;j=0
    while m:
        b=m&-m;m-=b
        if v&b:o|=1<<j
        j+=1
    return o

def floors(binary,inputs,rows,target,g,b,seconds=30):
    full=(1<<rows)-1;out=[];end=time.monotonic()+seconds
    for v in inputs:
        if time.monotonic()>=end:break
        m=full^v;t=target&m
        if not t or t==m:continue
        vs=tuple(compress(x,m) for x in inputs);q=compress(t,m)
        # A NONE result proves the next integer floor on the sampled
        # projection, without any externally extracted numeric hints.
        for k in range(max(0,g-1),max(-1,g-5),-1):
            if time.monotonic()>=end:break
            result,_=run(binary,vs,m.bit_count(),q,k,b,120000,3)
            if result=='none':
                out.append((m,k+1));break
            if result=='found':break
    return out

def main(binary,source,count):
    data=json.loads(Path(source).read_text())
    for x in data[:count]:
        e=parse(x['statement']);f=truth(8,e);rows=rows_for(8,f)
        inputs=masks(8,rows);target=sum(f[r]<<i for i,r in enumerate(rows));g=x['M']-1
        t=time.monotonic();p=floors(binary,inputs,len(rows),target,g,1,25)
        print('floor',x['gid'],g,[(hex(m),l) for m,l in p],round(time.monotonic()-t,2),flush=True)
        for use in (False,True):
            t=time.monotonic()
            result,stats=run(binary,inputs,len(rows),target,g,1,500000,10,projections=p if use else ())
            print('result',x['gid'],use,result,stats,round(time.monotonic()-t,2),flush=True)
if __name__=="__main__":main(sys.argv[1],sys.argv[2],int(sys.argv[3]))
