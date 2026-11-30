"""Offline witness extraction from a pinned public git tree; never execute Lean."""
import json
import re
import subprocess
import sys
from pathlib import Path
from gen import parse, lean_witness, valid, promise, transpose

mirror,rev,out=sys.argv[1:]
def git(*args):
    return subprocess.check_output(["git","--git-dir="+mirror,*args])
rev=git("rev-parse",rev).decode().strip()
files=git("ls-tree","-r",rev,"lean/PEqualNP/Outside").decode().splitlines()
entries={}
seen=0
batch=subprocess.Popen(["git","--git-dir="+mirror,"cat-file","--batch"],
                       stdin=subprocess.PIPE,stdout=subprocess.PIPE)
def read_blob(blob):
    batch.stdin.write(blob.encode()+b"\n");batch.stdin.flush()
    header=batch.stdout.readline().split()
    if len(header)!=3 or header[1]!=b"blob":raise ValueError("expected blob")
    size=int(header[2])
    data=batch.stdout.read(size)
    if len(data)!=size or batch.stdout.read(1)!=b"\n":raise ValueError("truncated blob")
    return data

for f in files:
    metadata,path=f.split("\t",1)
    m=re.fullmatch(r"lean/PEqualNP/Outside/L_meta_(\d+)\.lean",path)
    if not m or not 68000<=int(m[1])<=100000:continue
    blob=metadata.split()[-1]
    src=read_blob(blob).decode("utf-8",errors="replace")
    if "NestedCover.ReadsBack" not in src:continue
    theorem=re.search(r"theorem PEqualNP\.Outside\.L_meta_"+m[1]+r"\s*:\s*(.*?)\s*:=\s*by",src,re.S)
    if not theorem:continue
    parsed=parse(theorem[1])
    if not parsed:continue
    p,_=parsed
    sol=lean_witness(p,src)
    if sol is None:continue
    seen+=1
    # Keep separate monotone/general witnesses, with the best size in each orbit.
    q,_=transpose(p,sol)
    key=(min(promise.iso_key(p)[0],promise.iso_key(q)[0]),p[-1])
    if key not in entries or len(sol[0])<len(entries[key]["solution"][0]):
        entries[key]={"problem":p,"solution":sol,"gap":"L-meta-"+m[1],"blob":blob}
batch.stdin.close();batch.wait()
Path(out).write_text(json.dumps({"base":rev,"audited":seen,"entries":list(entries.values())},separators=(",",":"))+"\n")
print("public audited witnesses",seen,"unique classes",len(entries))
