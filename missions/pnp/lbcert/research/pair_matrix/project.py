"""Projection accounting for two-output promised matrices.

A removed row/column may be charged once when a cell on that line and a
cell differing only in that coordinate have unequal target values. Both
complementary outputs are needed: one must violate the directed implication.
This is a computational exploration of the ghost-accounting argument in
accepted L_clb_160, not a formal proof generator.
"""
import argparse
from itertools import combinations, permutations
import json
from pathlib import Path
from sat import Encoding, inputs

def canon(mask,n):
    full=(1<<(n*n))-1
    best=full
    for r in permutations(range(n)):
        for c in permutations(range(n)):
            for tr in (False,True):
                v=sum(1<<(n*c[j]+r[i] if tr else n*r[i]+c[j])
                      for i in range(n) for j in range(n) if mask>>(n*i+j)&1)
                best=min(best,v,full^v)
    return best

def projection(mask,n,rows,cols):
    return sum(((mask>>(n*i+j))&1)<<(len(cols)*a+b)
               for a,i in enumerate(rows) for b,j in enumerate(cols))

def charges(mask,n,rows,cols):
    def bit(i,j):return mask>>(n*i+j)&1
    result=[]
    for i in set(range(n))-set(rows):
        for j in cols:
            options=[a for a in rows if bit(i,j)!=bit(a,j)]
            if options:
                result.append((i*n+j,options[0]*n+j));break
    for j in set(range(n))-set(cols):
        for i in rows:
            options=[b for b in cols if bit(i,j)!=bit(i,b)]
            if options:
                result.append((i*n+j,i*n+options[0]));break
    return result

def verify_charge(n,rows,cols,pairs):
    raw=inputs(n)
    core=sum(1<<(n*i+j) for i in rows for j in cols)
    ghosts=[w for w in raw if w&core==0]
    # Each initially non-ghost signal respects every obligation; each
    # initially ghost signal violates at most one. Distinct source lines
    # prevent counting the same ghost input twice.
    def violations(w):return sum(bool(w>>s&1) and not bool(w>>t&1) for s,t in pairs)
    return all(violations(w)==0 for w in raw if w&core) and all(violations(w)<=1 for w in ghosts)

def project_options(mask,n=4,m=3):
    for rows in combinations(range(n),m):
        for cols in combinations(range(n),m):
            small=projection(mask,n,rows,cols)
            if small in (0,(1<<(m*m))-1):continue
            pairs=charges(mask,n,rows,cols)
            assert verify_charge(n,rows,cols,pairs)
            yield dict(core=canon(small,m),projection=small,rows=rows,cols=cols,pairs=pairs,charge=len(pairs))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True);p.add_argument("--budget",type=int,default=30000)
    p.add_argument("--census",type=Path);p.add_argument("--mask",type=int,default=862)
    a=p.parse_args()
    options=list(project_options(a.mask))
    # Census all core classes of the target and of accepted paired proofs.
    classes=sorted({x["core"] for x in options})
    records=[]
    for mask in classes:
        print("core",mask,flush=True)
        # A size-k circuit can pad with binary identity gates; this encoding
        # has no live restriction. Constants can be simplified out for two
        # nonconstant outputs. Solver UNSAT is only research evidence here.
        for k in range(8,14):
            r=Encoding(3,k,mask).solve(a.budget)
            records.append(r)
            print(k,r["status"],r["seconds"],flush=True)
            a.output.write_text(json.dumps(dict(mask=a.mask,options=options,records=records),indent=2)+"\n")
            if r["status"] is True:break
    if a.census:
        known=json.loads(a.census.read_text())["records"]
        for row in known:
            if not row["negative"]:continue
            print("accepted negative",row["mask"],row["bound"],flush=True)

if __name__=="__main__":main()
