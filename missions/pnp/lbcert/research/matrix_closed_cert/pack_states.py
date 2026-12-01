"""Encode a finite exclusion certificate as sorted dictionary-key deltas.
Data is untrusted. The independent verifier checks every root and edge.
"""
import collections,struct,sys,hashlib,json
from pathlib import Path

def encode(states,t,k):
    states=set(states)
    if not states:raise ValueError('empty')
    values=sorted({x for b,u,n,*a in states for x in a})
    if not 1<=len(values)<=4096:raise ValueError('dictionary')
    ids={x:i for i,x in enumerate(values)}
    groups=collections.defaultdict(list)
    for b,u,n,*a in states:
        if not (0<=b<=k and 0<=u<=k and b+u<=k and 1<=n<=min(10,b+1) and len(a)==n and a==sorted(set(a))):
            raise ValueError('malformed state')
        if any(not 0<x<(1<<25)-1 for x in a):raise ValueError('improper')
        key=0
        for x in a:key=key*len(values)+ids[x]
        groups[b,u,n].append(key)
    out=bytearray(struct.pack('<4sIHHH',b'PC01',t,k,len(values),len(groups)))
    for v in values:out.extend(struct.pack('<I',v))
    for (b,u,n),keys in sorted(groups.items()):
        data=bytearray();last=0
        for x in sorted(keys):
            y=x-last;last=x
            while y>=128:data.append(128|(y&127));y>>=7
            data.append(y)
        out.extend(struct.pack('<BBBII',b,u,n,len(keys),len(data)));out.extend(data)
    return bytes(out),dict(states=len(states),dictionary=len(values),groups=len(groups),bytes=len(out),sha256=hashlib.sha256(out).hexdigest(),target=t,bound=k)

def load(path):
    return [tuple(map(int,s.split())) for s in Path(path).read_text().splitlines()]

if __name__=='__main__':
    t,k=map(int,sys.argv[2:4]);raw,meta=encode(load(sys.argv[1]),t,k)
    Path(sys.argv[4]).write_bytes(raw);print(json.dumps(meta,indent=2))
