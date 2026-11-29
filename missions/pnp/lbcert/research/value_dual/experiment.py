"""Numerical sensitivity experiment only; see README for the semantic caveat."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"value_exact"))
from census import Floors

def dual(t,n):
    return ((1<<(1<<n))-1)^sum((t>>((1<<n)-1-x)&1)<<x for x in range(1<<n))

def experiment(d):
    facts=d["facts"]+[dict(x,table=dual(x["table"],x["n"]),dual=True,
                           source_table=x["table"]) for x in d["facts"]]
    f=Floors(facts)
    rows=[]
    for x in d["rows"]:
        l,c=f.lower(x["table"],6)
        if x["upper"] is not None and l>x["upper"]:
            raise ValueError(("inconsistent",x["gid"],l,x["upper"]))
        if l>x["lower"]:
            rows.append(dict(gid=x["gid"],old=x["lower"],lower=l,upper=x["upper"],chain=c))
    return dict(revision=d["revision"],results=rows)

if __name__=="__main__":
    print(json.dumps(experiment(json.load(open(sys.argv[1]))),indent=2))
