"""Combine source-attested numeric restriction hints with gate-elimination plans."""
import itertools
import json
from functools import lru_cache
from pathlib import Path
import sys
from census import canon
from floors import restriction

def active_graph(edges):
    vs=sorted({v for e in edges for v in e})
    m={v:i for i,v in enumerate(vs)}
    e=tuple(sorted((m[a],m[b]) for a,b in edges))
    return len(vs),e

def load_index(data):
    index={}
    for r in data["history"]:
        if r["family"]!="signed":continue
        for z,l in r["floors"]:
            _,e=restriction(r["edges"],z);n,e=active_graph(e)
            if not e:continue
            key=(n,canon(e,n)[0])
            if key not in index or index[key]["bound"]<l:
                index[key]=dict(bound=l,source=r["source"],source_zero=z,blob=r["blob"],source_edges=e)
    return index

class Refine:
    def __init__(self,bounds,index):
        self.b=bounds;self.index=index
        self.lower=lru_cache(maxsize=250000)(self._lower)
    def source(self,f):
        if not f or any(t.bit_count()!=2 for t in f):return None
        e=tuple(tuple(self.b.indices(t)) for t in f)
        n,e=active_graph(e)
        if n<2:return None
        return self.index.get((n,canon(e,n)[0]))
    def _lower(self,f):
        b=self.b;vs=b.indices(b.active(f))
        if len(vs)<=1:return 0,("zero",)
        R={(i,c):b.rest(f,i,c) for i in vs for c in (False,True)}
        B={ic:self.lower(g)[0] for ic,g in R.items()}
        h=self.source(f)
        best=(h["bound"],("source",h)) if h else (0,("zero",))
        for i in vs:
            for c in (False,True):
                if b.nonconstant(R[i,c]) and B[i,c]+1>best[0]:
                    best=(B[i,c]+1,("one",i,c))
            if all(b.nonconstant(R[i,c]) for c in (False,True)):
                v=min(B[i,False],B[i,True])+2
                if v>best[0]:best=(v,("two",i))
        def opt(i,j,s,u):
            if not b.active(R[j,not u])>>i&1:return 0
            return max((B[i,c]+delta for c,delta in ((not s,3),(s,2)) if b.nonconstant(R[i,c])),default=0)
        v=min(max(opt(i,j,s,u),opt(j,i,u,s)) for i,j in itertools.combinations(vs,2) for s,u in itertools.product((False,True),repeat=2))
        return (v,("three",)) if v>best[0] else best

def main(census,targets,output,root):
    sys.path.insert(0,root)
    from missions.pnp.lbcert.generators.gateelim import bounds
    data=json.loads(Path(census).read_text());index=load_index(data);r=Refine(bounds,index)
    print("active cofactor classes",len(index),flush=True)
    out=[]
    for x in json.loads(Path(targets).read_text()):
        f=bounds.normalize((1<<a)|(1<<b) for a,b in x["edges"])
        base=bounds.lower(f)[0];val,plan=r.lower(f)
        result=dict(target=x["target"],base=base,hint=val,witness=x["witness_size"],gap=x["witness_size"]-val,plan=plan)
        out.append(result);print(result,flush=True)
    Path(output).write_text(json.dumps(out,indent=2))
if __name__=="__main__":main(*sys.argv[1:5])
