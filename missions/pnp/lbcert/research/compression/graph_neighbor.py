"""Bounded, audited neighborhood search over public graph circuit witnesses."""
import collections
import itertools
import math
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from graph_extract import evaluate, target, compact

EDGES=list(itertools.combinations(range(8),2))
EDGEINDEX={e:i for i,e in enumerate(EDGES)}
PERMS=list(itertools.permutations(range(8)))


def run(corpus,baseline,out,seconds):
    if not math.isfinite(seconds) or not 0<seconds<=600:
        raise ValueError("invalid time budget")
    seeds=sorted(corpus["rows"],key=lambda r:(len(r["gates"]),r["id"]))
    rows=baseline
    if not 1<=len(rows)<=128 or not 1<=len(seeds)<=5000:
        raise ValueError("target or seed count exceeds bounded search")
    def audit(es,gs):
        es=[tuple(e) for e in es]
        if not es or len(set(es))!=len(es) or any(e not in EDGEINDEX for e in es):
            raise ValueError("invalid graph")
        if not 1<=len(gs)<=24 or evaluate(gs,7+len(gs))!=target(es):
            raise ValueError("invalid seed/baseline witness")
    for r in seeds:
        audit(r["edges"],r["gates"])
    for gid,old,new,_,_,es,gs in rows:
        audit(es,gs)
        if new!=len(gs):
            raise ValueError("baseline cost mismatch")
    with tempfile.TemporaryDirectory(prefix="graph-neighbor-") as tmp:
        d=Path(tmp);exe=d/"search";t=d/"targets";s=d/"seeds"
        with t.open("w") as f:
            print(len(rows),file=f)
            for gid,old,new,_,_,edges,gates in rows:
                print(sum(1<<EDGEINDEX[tuple(sorted(e))] for e in edges),new,file=f)
        with s.open("w") as f:
            print(len(seeds),file=f)
            for r in seeds:print(len(r["gates"]),*(x for g in r["gates"] for x in g),file=f)
        subprocess.run(["cc","-O3","-o",str(exe),str(Path(__file__).with_name("graph_neighbor.c"))],check=True,timeout=30)
        q=subprocess.run([str(exe),str(t),str(s),str(seconds)],capture_output=True,text=True,check=True,timeout=seconds+45)
    print(q.stderr,flush=True)
    found={}
    for line in q.stdout.splitlines():
        source,i,j,n,cost,*raw=map(int,line.split())
        if not (0<=source<len(seeds) and 0<=i<len(rows) and 0<=j<len(PERMS) and 0<n<=24 and len(raw)==3*n):
            raise ValueError("invalid search output")
        gid,old,new,_,_,edges,_=rows[i]
        inv=[PERMS[j].index(k) for k in range(8)]
        gates=[(o,inv[a] if a<8 else a,inv[b] if b<8 else b) for o,a,b in zip(raw[::3],raw[1::3],raw[2::3])]
        evaluate(gates,7+n)  # reject invalid dead gates too
        gates=compact(gates,7+n)
        if not (len(gates)==cost and cost<new and evaluate(gates,7+cost)==target(edges)):
            raise ValueError("search result failed full independent audit")
        if gid not in found or len(found[gid]["gates"])>cost:
            found[gid]={"gap":gid,"old":new,"edges":edges,"gates":gates,"source_id":seeds[source]["id"],"source_commit":seeds[source]["commit"],"source_blob":seeds[source]["blob"]}
    Path(out).write_text(json.dumps({"revision":corpus["revision"],"target_count":len(rows),"seed_count":len(seeds),"improvements":list(found.values())},indent=2)+"\n")
    print("improved",len(found),"gate savings",sum(x["old"]-len(x["gates"]) for x in found.values()),"sizes",collections.Counter(len(x["gates"]) for x in found.values()),flush=True)


if __name__=="__main__":
    run(json.loads(Path(sys.argv[1]).read_text()),json.loads(Path(sys.argv[2]).read_text()),sys.argv[3],float(sys.argv[4]))
