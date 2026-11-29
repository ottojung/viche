"""Validate exact restriction row correspondence from source-attested floors."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from census import parse,canon
from floors import restriction
from bench_signed import truth

def literal(src,name):
    m=re.search(r"(?m)^def "+name+r" : (?:Nat|ℕ) := (0x[0-9a-f]+|\d+)\s*$",src)
    if not m:raise ValueError("unsupported literal "+name)
    return int(m[1],0)

def read(mirror,rev,gid,expected):
    path=f"lean/PEqualNP/Outside/L_meta_{gid}.lean";git=["git","--git-dir="+mirror]
    oid=subprocess.check_output(git+["rev-parse",rev+":"+path],text=True).strip()
    if oid!=expected:raise ValueError("source blob mismatch")
    data=subprocess.check_output(git+["show",rev+":"+path])
    s=data.decode()
    if re.search(r"[\u0400-\u052f]",s):raise ValueError("unsupported source language")
    return data,s

def audit(mirror,rev,row):
    h=row["best"];z=h["zero"];sz=h["source_zero"];gid=h["source"]
    data,s=read(mirror,rev,gid,h["blob"])
    m=re.search(r"(?m)^theorem PEqualNP\.Outside\.L_meta_"+str(gid)+r"\s*:",s)
    source=parse(s[m.end():].split(":=",1)[0])
    if source is None:raise ValueError("unrecognized source statement")
    n,e=restriction(row["edges"],z);nn,se=restriction(source,sz)
    e=tuple(e);se=tuple(se)
    a,order=canon(e,n);b,sorder=canon(se,nn)
    if n!=nn or a!=b:raise ValueError("restriction not isomorphic")
    tk=[i for i in range(8) if not z>>i&1];sk=[i for i in range(8) if not sz>>i&1]
    perm={sk[sorder[i]]:tk[order[i]] for i in range(n)}
    if {tuple(sorted((perm[sk[u]],perm[sk[v]]))) for u,v in se}!={tuple(sorted((tk[u],tk[v]))) for u,v in e}:
        raise ValueError("edge mapping failed")
    found=re.search(r"(?m)^def rawP : List ℕ := \[(0x[0-9a-f, x]+)\]\s*$",s)
    if not found:raise ValueError("unsupported rawP")
    words=[int(v.strip(),16) for v in found[1].split(",")]
    N=literal(s,"NN");aa=literal(s,"AA");tg=literal(s,"TG")
    if len(words)!=8 or not 256<=N<=4096:raise ValueError("bad dimensions")
    full=(1<<N)-1;kz=0
    for i,w in enumerate(words):
        if sz>>i&1:kz|=(w|(w>>N))&full
    lz=aa&(full^kz);fz=((1<<256)-1)&(full^kz)
    mask=lz|fz|(lz<<N);target=tg&mask
    if not target or target==mask:raise ValueError("constant source projection")
    sf=truth(8,source);tf=truth(8,row["edges"]);rows=[]
    bits=mask
    while bits:
        bit=bits&-bits;bits-=bit;i=bit.bit_length()-1
        src=sum(((w>>i)&1)<<j for j,w in enumerate(words))
        t=sum(((src>>j)&1)<<k for j,k in perm.items())
        if src&sz or t&z or sf[src]!=tf[t] or tf[t]!=bool(target&bit):
            raise ValueError("source/target row mismatch")
        rows.append(t)
    # The source floor is an attested statement, not a fresh kernel receipt.
    floor_pattern=r"(?m)^lemma p_\d+ : Imp \[\] "+str(sz)+" "+str(h["bound"])+r" :="
    floor=re.search(floor_pattern,s)
    if not floor:raise ValueError("missing attested floor")
    grade=bool(re.search(r"(?m)^lemma g_\d+ : HasGrade 1 \("+str(sz)+r",\s*"+str(h["bound"])+r"\) :=",s))
    return dict(target=row["target"],source=gid,source_sha256=hashlib.sha256(data).hexdigest(),
                source_blob=h["blob"],source_bytes=len(data),source_zero=sz,target_zero=z,
                source_floor=h["bound"],source_grade_one=grade,source_to_target=perm,
                rows=len(rows),distinct_rows=len(set(rows)),projection_hex=hex(mask),
                target_hex=hex(target),prefix_bytes=len(s[:floor.start()].encode()))

def main(mirror,rev,targets,output):
    out=[]
    for r in json.loads(Path(targets).read_text()):
        if r["gap"]>2:continue
        try:
            q=audit(mirror,rev,r);out.append(q)
            print({k:v for k,v in q.items() if not k.endswith("_hex")},flush=True)
        except (ValueError,AttributeError,subprocess.CalledProcessError) as e:print(r["target"],"refused",str(e)[:200],flush=True)
    Path(output).write_text(json.dumps(out,indent=2))
if __name__=="__main__":main(*sys.argv[1:5])
