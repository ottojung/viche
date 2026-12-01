"""Research-only pool of ordinary resolution clauses from public proofs."""
from pathlib import Path
import sys
import itertools,re,json
from collections import Counter,defaultdict
SRC=Path(sys.argv[1]) if len(sys.argv)>1 else Path('cert_4_3.lean')
V=12;FULL=(1<<V)-1
def encode(lits):
    p=n=0
    for x,y,s in lits:
        bit=1<<(int(x)*3+int(y))
        if s=='true':p|=bit
        else:n|=bit
    return p,n

def parse(s):
    r=[]
    for line in s.splitlines():
        m=re.match(r'\s*\((\{[^}]*\}|∅),\s*(?:none|some )',line)
        if m:r.append(encode(re.findall(r'\(\((\d+), (\d+)\), (true|false)\)',m[1])))
    return r
def axioms():
    return {(7<<(3*i),0) for i in range(4)}|{(0, (1<<(3*i+j))|(1<<(3*k+j))) for i,k in itertools.combinations(range(4),2) for j in range(3)}
def transport(c,perm):
    return tuple(sum(1<<perm[i] for i in range(V) if w>>i&1) for w in c)
def edges(pool):
    ix={c:i for i,c in enumerate(pool)}
    out=[[] for _ in pool]
    for a,(p,n) in enumerate(pool):
        for b in range(a):
            q,m=pool[b]
            clash=(p&m)|(q&n)
            if not clash or clash&(clash-1):continue
            c=((p|q)&~clash,(n|m)&~clash)
            z=ix.get(c)
            if z is not None and z!=a and z!=b:out[z].append((a,b,clash.bit_length()-1))
    return out
def main():
    raw=SRC.read_text()
    assert not re.search(r'[\u0400-\u052f]',raw)
    cs=parse(raw);ax=axioms()
    assert len(cs)==58 and ax<=set(cs) and (0,0) in cs
    pool=set()
    for p in itertools.permutations(range(4)):
        for q in itertools.permutations(range(3)):
            perm=[3*p[i]+q[j] for i in range(4) for j in range(3)]
            pool.update(transport(c,perm) for c in cs)
    pool=sorted(pool,key=lambda c:((c[0]|c[1]).bit_count(),c))
    es=edges(pool)
    print('pool',len(pool),'widths',Counter((p|n).bit_count() for p,n in pool),'edges',sum(map(len,es)),'max parents',max(map(len,es)))
    Path('php-pool.json').write_text(json.dumps(dict(clauses=pool,edges=es,axioms=[i for i,c in enumerate(pool) if c in ax]),indent=2)+'\n')
if __name__=='__main__':main()
