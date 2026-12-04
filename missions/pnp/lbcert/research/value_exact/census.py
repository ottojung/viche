"""Read-only census of accepted exact circuit sizes and restriction floors.

The report is a research lead, not a certificate. Every source is pinned to
the checked upstream tree. No desk acquisition or publication.
"""
import argparse
import collections
import functools
import hashlib
import os
import tempfile
import json
from pathlib import Path
import re
import subprocess
import sys
import time

FULL=(1<<64)-1
VALUE_PATH=re.compile(r"lean/PEqualNP/Outside/(V_meta_\d+__k(\d+))\.lean")
TABLE=r"\((\d+)\s*:\s*ℕ\)\.testBit\s*\(PEqualNP\.MetaComplexity\.tableIndex x\)"
LOW=re.compile(r"(?m)^lemma (lo(\d+)) \(t : Nat\) \(h : HasCircuitSize 6 \(tableFn (\d+)\) t\) : (\d+) ≤ t :=")

def active(t,n=6):
    return tuple(i for i in range(n) if any((t>>x^t>>(x^(1<<i)))&1 for x in range(1<<n)))

def restrict(t,i,b,n):
    return sum(((t>>((x&((1<<i)-1))|((x>>i)<<(i+1))|(int(b)<<i)))&1)<<x for x in range(1<<(n-1)))

def compress(t,n):
    a=active(t,n)
    return sum(((t>>sum(((x>>j)&1)<<i for j,i in enumerate(a)))&1)<<x
               for x in range(1<<len(a))),len(a),a

def expand(t,n,positions,width=6):
    return sum(((t>>sum(((x>>i)&1)<<j for j,i in enumerate(positions)))&1)<<x
               for x in range(1<<width))

class Orbits:
    def __init__(self):
        self.cache={}
        self.swaps={}
    def canon(self,t,n):
        t,n,_=compress(t,n)
        key=(n,t)
        if key in self.cache:return self.cache[key]
        if n not in self.swaps:
            self.swaps[n]=[(sum(1<<x for x in range(1<<n) if x>>i&1 and not x>>(i+1)&1),1<<i)
                           for i in range(n-1)]
        seen={t};todo=[t]
        for a in todo:
            for mask,shift in self.swaps[n]:
                # Move the adjacent variable bit positions by swapping exactly
                # the pairs of truth table rows whose two bits differ.
                q=(a^(a>>shift))&mask
                b=a^q^(q<<shift)
                if b not in seen:seen.add(b);todo.append(b)
        k=(n,min(seen))
        for a in seen:self.cache[n,a]=k
        return k

def extract(src,n,sha,path,mod,k):
    facts=[]
    if re.search(r"[\u0400-\u052f]",src):return [],"language"
    # Only full, literal six-input exact-size theorem shapes.
    m=re.search(r"(?ms)^theorem PEqualNP\.Outside\."+re.escape(mod)+r"\s*:\s*(.*?)\s*:=",src)
    if not m:return [],"missing theorem"
    stmt=" ".join(m[1].split()).strip()
    if stmt.startswith("(") and stmt.endswith(")"):stmt=stmt[1:-1]
    shape=(r"PEqualNP\.MetaComplexity\.HasCircuitSize ([1-6]) \(fun x : Fin \1 → Bool => "
           +TABLE+r"\) (\d+) ∧ ∀ t : ℕ, PEqualNP\.MetaComplexity\.HasCircuitSize \1 \(fun x : Fin \1 → Bool => "
           +TABLE+r"\) t → (\d+) ≤ t")
    q=re.fullmatch(shape,stmt)
    if not q or q[2]!=q[4] or int(q[3])!=k or int(q[5])!=k:
        return [],"unrecognized exact theorem"
    width,table=int(q[1]),int(q[2])
    if table.bit_length()>1<<width:return [],"nonliteral width"
    facts.append(dict(table=table,n=width,lower=k,upper=k,source=path,blob=sha,kind="exact",bytes=n))
    # Internal lower declarations are only indexed as source-attested hints.
    # Require the exact tableFn definition, and later verify dependencies.
    if re.search(r"(?m)^def tableFn \(a : Nat\) \(x : Fin 6 → Bool\) : Bool := a\.testBit \(tableIndex x\)$",src):
        for a in LOW.finditer(src):
            if a[2]!=a[3]:continue
            t,k2=int(a[2]),int(a[4])
            if t<=FULL:
                facts.append(dict(table=t,n=6,lower=k2,source=path,blob=sha,kind="internal",lemma=a[1],bytes=n))
    return facts,None


def load_cache(path,version):
    if path is None:return {}
    try:
        d=json.loads(Path(path).read_text())
        if d.get("version")==version and isinstance(d.get("blobs"),dict):
            return d["blobs"]
    except (OSError,ValueError,AttributeError):
        pass
    return {}


def cached_entry(cache,key,sha,path,k):
    entry=cache.get(key)
    if not isinstance(entry,list) or len(entry)!=2:return None
    facts,skip=entry
    if not isinstance(facts,list) or skip not in (None,"language","missing theorem","unrecognized exact theorem","nonliteral width"):
        return None
    if bool(facts)!=(skip is None):return None
    for i,f in enumerate(facts):
        if not isinstance(f,dict) or f.get("blob")!=sha or f.get("source")!=path:
            return None
        if type(f.get("n")) is not int or not 1<=f["n"]<=6 or type(f.get("table")) is not int or not 0<=f["table"]<1<<(1<<f["n"]):
            return None
        if type(f.get("lower")) is not int or f["lower"]<0 or type(f.get("bytes")) is not int or f["bytes"]<0:
            return None
        if i==0:
            if f.get("kind")!="exact" or f.get("lower")!=k or type(f.get("upper")) is not int or f["upper"]!=k:return None
        elif f.get("kind")!="internal" or f["n"]!=6 or not re.fullmatch(r"lo\d+",str(f.get("lemma",""))):
            return None
    return entry


def save_cache(path,version,blobs):
    if path is None:return
    tmp=None
    try:
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w",dir=path.parent,prefix=".value-corpus-",delete=False) as f:
            tmp=f.name
            json.dump(dict(version=version,blobs=blobs),f,separators=(",",":"))
        os.replace(tmp,path)
        tmp=None
    except OSError:
        pass  # an optional research cache never blocks proof generation
    finally:
        if tmp is not None:
            try:os.unlink(tmp)
            except OSError:pass


def accepted(mirror,revision,cache=None):
    git=["git","--git-dir="+str(mirror)]
    rev=subprocess.check_output(git+["rev-parse",revision],text=True).strip()
    tree=subprocess.check_output(git+["ls-tree","-r",rev,"lean/PEqualNP/Outside"],text=True)
    blobs=[]
    for line in tree.splitlines():
        meta,path=line.split("\t",1)
        m=VALUE_PATH.fullmatch(path)
        if m:blobs.append((meta.split()[2],path,m[1],int(m[2])))
    version=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    old=load_cache(cache,version);new={}
    facts=[];skipped=collections.Counter();p=None
    try:
        for sha,path,mod,k in blobs:
            key=sha+":"+path
            entry=cached_entry(old,key,sha,path,k)
            if entry is None:
                if p is None:
                    p=subprocess.Popen(git+["cat-file","--batch"],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
                p.stdin.write((sha+"\n").encode());p.stdin.flush()
                hdr=p.stdout.readline().split()
                if len(hdr)!=3 or hdr[0].decode()!=sha or hdr[1]!=b"blob":
                    raise ValueError("unexpected source blob response")
                n=int(hdr[2]);src=p.stdout.read(n).decode("utf-8","replace");p.stdout.read(1)
                entry=list(extract(src,n,sha,path,mod,k))
            new[key]=entry
            found,skip=entry
            facts.extend(found)
            if skip:skipped[skip]+=1
    finally:
        if p is not None:
            p.stdin.close();p.wait();p.stdout.close()
    # Cache only files present in the requested immutable tree. Concurrent
    # writers may lose a cache hit, never add a source to that tree.
    if cache is not None and (old.keys()!=new.keys() or any(old.get(k)!=v for k,v in new.items())):
        save_cache(cache,version,new)
    return rev,len(blobs),facts,dict(skipped)

class Floors:
    def __init__(self,facts):
        self.orbits=Orbits();self.index={}
        for f in facts:
            key=self.orbits.canon(f["table"],f.get("n",6))
            old=self.index.get(key)
            if old is None or (f["lower"],-f["bytes"])>(old["lower"],-old["bytes"]):self.index[key]=f
    def lookup(self,t,n):
        return self.index.get(self.orbits.canon(t,n))
    @functools.lru_cache(None)
    def lower(self,t,n):
        z,n,_=compress(t,n)
        if n==0:return 0,[]
        f=self.lookup(z,n)
        best=n-1;chain=[]
        if f and f["lower"]>best:
            best=f["lower"];chain=[dict(kind="source",table=z,n=n,fact=f)]
        for i in range(n):
            for b in (False,True):
                q=restrict(z,i,b,n)
                if q in (0,(1<<(1<<(n-1)))-1):continue
                l,c=self.lower(q,n-1)
                if l+1>best:
                    best=l+1;chain=[dict(kind="restriction",table=z,n=n,i=i,b=b,child=q)]+c
        return best,chain

@functools.lru_cache(8)
def weight_masks(n):
    return tuple(sum(1<<x for x in range(1<<n) if x.bit_count()==w)
                 for w in range(n+1))

def orbit_signature(t,n):
    """Necessary permutation invariants, never sufficient to transfer proof."""
    masks=weight_masks(n)
    weights=tuple((t&m).bit_count() for m in masks)
    counts=tuple(sorted(sum((t>>x)&1 for x in range(1<<n) if x>>i&1)
                        for i in range(n)))
    return n,weights,counts

class QueryFloors(Floors):
    """Small per-query index; expand permutation orbits only on matching signatures."""
    def __init__(self,facts):
        self.orbits=Orbits()
        self.buckets=collections.defaultdict(list)
        for f in facts:
            z,n,_=compress(f["table"],f.get("n",6))
            self.buckets[orbit_signature(z,n)].append((z,f))
    @functools.lru_cache(None)
    def candidates(self,t,n):
        z,n,_=compress(t,n)
        rows=self.buckets.get(orbit_signature(z,n),())
        if not rows:return ()
        key=self.orbits.canon(z,n)
        return tuple(f for table,f in rows if self.orbits.canon(table,n)==key)
    def lookup(self,t,n):
        return max(self.candidates(t,n),
                   key=lambda f:(f["lower"],-f["bytes"]),default=None)

def upper(t,seconds):
    # Audited constructive witness only. Decreasing functions use an actual
    # paid NOT on an increasing witness for their output complement.
    import monotone_witness as mw
    import onenot
    increasing=all(not(t>>x&1) or t>>(x|1<<i)&1 for x in range(64) for i in range(6))
    f=t if increasing else FULL^t
    if not all(not(f>>x&1) or f>>(x|1<<i)&1 for x in range(64) for i in range(6)):return None
    bits=[f>>x&1 for x in range(64)]
    w=mw.synthesize(6,bits,width=3,budget=seconds,decompose=True)
    if w is None:return None
    if not all(onenot.evaluate(6,w,x)==bits[x] for x in range(64)):
        raise ValueError("invalid constructive witness")
    return len(w)+int(not increasing)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mirror",type=Path);p.add_argument("frontier",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--seconds",type=float,default=.3);p.add_argument("--revision",default="refs/remotes/upstream/main")
    a=p.parse_args()
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"onenot"))
    rev,num,facts,skips=accepted(a.mirror,a.revision)
    f=Floors(facts)
    print("revision",rev,"files",num,"facts",collections.Counter(x["kind"] for x in facts),"classes",len(f.index),"skipped",skips,flush=True)
    data=json.loads(a.frontier.read_text());rows=[]
    for gid,t,points in data:
        l,chain=f.lower(t,6)
        u=upper(t,a.seconds)
        direct=f.index.get(f.orbits.canon(t,6))
        if u is not None and l>u:
            raise ValueError(("inconsistent bounds",gid,l,u,chain))
        rows.append(dict(gid=gid,table=t,points=points,lower=l,upper=u,chain=chain,direct=direct))
        if len(rows)%25==0:
            print("progress",len(rows),"equal",sum(r["lower"]==r["upper"] for r in rows),"direct",sum(bool(r["direct"]) for r in rows),flush=True)
    result=dict(revision=rev,source_files=num,facts=facts,skipped=skips,rows=rows)
    a.output.write_text(json.dumps(result,indent=2)+"\n")
    print("done",len(rows),"gaps",collections.Counter(r["upper"]-r["lower"] if r["upper"] is not None else None for r in rows),flush=True)
    print("equal",[(r["gid"],r["lower"],bool(r["direct"])) for r in rows if r["lower"]==r["upper"]],flush=True)
if __name__=="__main__":main()
