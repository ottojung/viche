"""Source-attested cofactor floor hints. No receipt or proof generation."""
import collections
import json
from pathlib import Path
import sys
from census import canon

def restriction(edges,z):
    keep=[v for v in range(8) if not (z>>v&1)]
    index={v:i for i,v in enumerate(keep)}
    e=tuple(sorted((index[a],index[b]) for a,b in edges if a in index and b in index))
    return len(keep),e

def hints(census):
    index={}
    total=0
    for row in census["history"]:
        if row["family"]!="signed":continue
        for z,l in row["floors"]:
            n,e=restriction(row["edges"],z)
            if not e or n<2:continue
            sig,perm=canon(e,n)
            key=(n,sig)
            old=index.get(key)
            if old is None or old["bound"]<l:
                index[key]=dict(bound=l,source=row["source"],blob=row["blob"],source_zero=z,source_order=perm,source_edges=e)
            total+=1
    return index,total

def find(edges,index):
    out=[]
    for z in range(1,256):
        n,e=restriction(edges,z)
        if not e or n<2:continue
        sig,perm=canon(e,n)
        h=index.get((n,sig))
        if h:
            out.append(dict(zero=z,order=perm,**h))
    return out

def main(path,out):
    d=json.loads(Path(path).read_text());index,total=hints(d)
    print("source floors",total,"unique",len(index), "by variable count",dict(collections.Counter(k[0] for k in index)),flush=True)
    results=[]
    for rows in d["targets"].values():
        for row in rows:
            q=find(row["edges"],index)
            # Numeric hints only: deleting a variable can save a gate
            # in a minimum circuit, but the exact Lean bridge must be
            # proved before using these values in a target theorem.
            essential=sum(1<<v for v in {v for e in row["edges"] for v in e})
            for x in q:x["estimated_full_floor"]=x["bound"]+(x["zero"]&essential).bit_count()
            best=max(q,key=lambda x:x["estimated_full_floor"]) if q else None
            results.append(dict(target=row["id"],negative=row["negative"],edges=row["edges"],matches=len(q),best=best))
    print("targets",len(results),"with hints",sum(bool(r["best"]) for r in results))
    print("positive",sum(not r["negative"] for r in results),"positive with hints",sum(not r["negative"] and bool(r["best"]) for r in results))
    for r in sorted((x for x in results if x["best"] and not x["negative"]),key=lambda x:-x["best"]["estimated_full_floor"])[:25]:
        q=r["best"];print(r["target"],"estimated floor",q["estimated_full_floor"],"source",q["source"],"delete",q["zero"],"source delete",q["source_zero"],"matches",r["matches"])
    Path(out).write_text(json.dumps(dict(revision=d["revision"],source_floors=total,unique=len(index),results=results),indent=2))

if __name__=="__main__":main(*sys.argv[1:3])
