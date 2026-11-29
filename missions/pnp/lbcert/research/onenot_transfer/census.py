"""Bounded census of accepted graph statements, independent of proof machinery."""
import collections
import hashlib
import itertools
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from functools import lru_cache

def parse(s):
    if "gates.get i" not in s or "gates'.length ≤ gates.length" not in s or "Fin 8 → Bool" not in s:
        return None
    if re.search(r"[\u0400-\u052f]",s):return None
    rows=re.findall(r"\[([0-9, ]+)\]\s*:\s*List ℕ",s)
    if len(rows)<6:return None
    try:
        vals=[tuple(map(int,row.split(","))) for row in rows]
    except ValueError:return None
    if len(set(vals))!=1:return None
    nums=vals[0]
    if len(nums)%2 or not nums:return None
    edges=tuple(sorted(tuple(sorted((a,b))) for a,b in zip(nums[::2],nums[1::2])))
    if len(set(edges))!=len(edges) or any(not 0<=a<b<8 for a,b in edges):return None
    return edges

@lru_cache(maxsize=50000)
def canon(edges,n=8):
    deg=[0]*n
    for a,b in edges:deg[a]+=1;deg[b]+=1
    groups=[[i for i,d in enumerate(deg) if d==k] for k in sorted(set(deg))]
    best=None;arg=None
    for parts in itertools.product(*(itertools.permutations(g) for g in groups)):
        order=sum(parts,())
        inverse={v:i for i,v in enumerate(order)}
        code=0
        for a,b in edges:
            i,j=sorted((inverse[a],inverse[b]))
            code|=1<<(j*(j-1)//2+i)
        if best is None or code<best:best,arg=code,order
    return best,arg

def read_blob(proc,oid,size_limit=524288):
    proc.stdin.write(oid.encode()+b"\n");proc.stdin.flush()
    head=proc.stdout.readline().split()
    if len(head)!=3:return None
    n=int(head[2])
    data=proc.stdout.read(n);end=proc.stdout.read(1)
    if len(data)!=n or end!=b"\n":raise IOError("truncated git object")
    if n>size_limit:return None
    return data

def main(mirror,rev,catalog,output,limit=800,budget=90):
    deadline=time.monotonic()+budget
    p=json.loads(Path(catalog).read_text())
    targets=collections.defaultdict(list)
    for x in p["gaps"]:
        if not x.get("offerable_now") or x.get("pr_open") or "one NOT" not in x.get("title",""):continue
        e=parse(x.get("statement",""))
        if e:
            sig,order=canon(e)
            targets[sig].append(dict(id=x["id"],negative=x["statement"].lstrip().startswith("¬"),edges=e,order=order))
    print("targets",sum(map(len,targets.values())),"classes",len(targets),flush=True)
    git=["git","--git-dir="+mirror]
    # Restrict to recent accepted files plus historically nearby IDs.
    recent=subprocess.check_output(git+["log","-"+str(limit),"--format=%s",rev],text=True)
    ids=set(int(x) for x in re.findall(r"^L-meta-(\d+)\b",recent,re.M))
    lines=subprocess.check_output(git+["ls-tree","-rl",rev,"lean/PEqualNP/Outside"],text=True)
    candidates=[]
    for line in lines.splitlines():
        m=re.fullmatch(r"\d+ blob ([0-9a-f]+)\s+(\d+)\tlean/PEqualNP/Outside/L_meta_(\d+)\.lean",line)
        if not m:continue
        oid,size,gid=m.groups();gid=int(gid)
        if gid in ids and int(size)<=524288:candidates.append((gid,oid))
    candidates.sort(key=lambda x: (not 59000<=x[0]<=60300,-x[0]))
    found=[];history=[];families=collections.Counter();scanned=0
    with subprocess.Popen(git+["cat-file","--batch"],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        for gid,oid in candidates:
            if time.monotonic()>=deadline:break
            if scanned%100==0:print("progress",scanned,"of",len(candidates),flush=True)
            data=read_blob(proc,oid)
            scanned+=1
            if data is None:continue
            s=data.decode("utf-8",errors="strict")
            if re.search(r"[\u0400-\u052f]",s):continue
            # Anchor to the exact final named theorem, rather than helper statements.
            pattern=r"(?m)^theorem PEqualNP\.Outside\.L_meta_"+str(gid)+r"\s*:"
            m=re.search(pattern,s)
            if not m:continue
            stmt=s[m.end():].split(":=",1)[0]
            e=parse(stmt)
            if not e:continue
            family="signed" if "signedImpossible" in s else ("not-root" if "bridge_not" in s else "free-not" if "no_d_binary" in s else "other")
            families[family]+=1
            floors=[]
            if family=="signed":
                for z,l in re.findall(r"(?m)^lemma p_\d+ : Imp \[\] (\d+) (\d+) :=",s):
                    z,l=int(z),int(l)
                    if 0<z<256 and 0<l<40:floors.append([z,l])
            history.append(dict(source=gid,blob=oid,family=family,negative=stmt.lstrip().startswith("¬"),edges=e,floors=floors))
            sig,order=canon(e)
            if sig in targets:
                found.append(dict(source=gid,blob=oid,family=family,negative=stmt.lstrip().startswith("¬"),edges=e,order=order,targets=targets[sig]))
        proc.stdin.close()
    print("scanned",scanned,"accepted one-NOT",dict(families),"matches",len(found),flush=True)
    Path(output).write_text(json.dumps(dict(revision=rev,targets=targets,scanned=scanned,total_candidates=len(candidates),families=families,matches=found,history=history),indent=2))
    for f in found[:30]:print(f["source"],f["family"],"neg",f["negative"],[(x["id"],x["negative"]) for x in f["targets"]],flush=True)

if __name__=="__main__":main(*sys.argv[1:5],int(sys.argv[5]) if len(sys.argv)>5 else 800)
