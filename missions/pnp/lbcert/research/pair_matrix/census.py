"""Census of checked two-output matrix bounds and audited literal witnesses.

Permutation/transpose/complement transfer is mathematical research evidence.
The generated catalog does not itself constitute a new Lean certificate.
"""
import argparse
from collections import defaultdict
from itertools import permutations
import json
import re
import subprocess
from pathlib import Path
from sat import inputs, replay

FULL=65535
THEOREM=re.compile(r"theorem PEqualNP\.Outside\.(L_clb_\d+)\s*:\s*(.*?\{\s*C with output := j\s*\}\s*\)*)\s*:=\s*",re.S)
MASK=re.compile(r"\((\d+)\s*:\s*ℕ\)\.testBit\s*\(4\s*\*\s*u\.val\s*\+\s*v\.val\)")
SIZE=re.compile(r"C\.size\s*≤\s*(\d+)")
GATE=re.compile(r"⟨(?:GateOp)?\.(and|or),\s*\[\s*(\d+)\s*,\s*(\d+)\s*\]⟩")
GATES=re.compile(r"\[\s*(⟨(?:GateOp)?\.(?:and|or),\s*\[[^\]]*\]⟩(?:\s*,\s*⟨(?:GateOp)?\.(?:and|or),\s*\[[^\]]*\]⟩)*)\s*\]",re.S)

def parse(st):
    if not all(x in st for x in ("Monotone2 C","Fin 4","C.output < 8 + C.size","{ C with output := j }")):
        return None
    masks=MASK.findall(st)
    size=SIZE.search(st)
    if len(masks)!=2 or masks[0]!=masks[1] or not size or not 0<=int(masks[0])<=FULL:return None
    if not re.search(r"fun u v\s*:\s*Fin 4\s*=>\s*!\s*\(",st):return None
    return int(masks[0]),int(size[1]),st.lstrip("( ").startswith("¬")

def transforms():
    for r in permutations(range(4)):
        for c in permutations(range(4)):
            for tr in (False,True):
                cells=tuple((4*c[j]+r[i] if tr else 4*r[i]+c[j]) for i in range(4) for j in range(4))
                wires=tuple(4+r[i] if tr else r[i] for i in range(4))+tuple(c[j] if tr else 4+c[j] for j in range(4))
                yield cells,wires

TRANSFORMS=tuple(transforms())
def transform(mask,cells):
    return sum(1<<cells[i] for i in range(16) if mask>>i&1)

def canon(mask):
    return min(min(t,FULL^t) for c,w in TRANSFORMS for t in (transform(mask,c),))

def audit_literal(src,mask,bound):
    best=None
    for m in GATES.finditer(src):
        g=[(int(op=="or"),int(a),int(b)) for op,a,b in GATE.findall(m[1])]
        if not g or len(g)>bound:continue
        w=inputs(4)
        for op,a,b in g:
            if not 0<=a<len(w) or not 0<=b<len(w):break
            w.append(w[a]|w[b] if op else w[a]&w[b])
        else:
            if mask in w and FULL^mask in w and (best is None or len(g)<len(best["gates"])):
                outs=[w.index(mask),w.index(FULL^mask)]
                assert replay(4,g,outs)==(mask,FULL^mask)
                best={"gates":g,"outputs":outs}
    return best

def transport(src,dst,witness):
    for c,w in TRANSFORMS:
        t=transform(src,c)
        if t not in (dst,FULL^dst):continue
        def wire(i):return w[i] if i<8 else i
        gates=[(op,wire(a),wire(b)) for op,a,b in witness["gates"]]
        outs=[wire(i) for i in witness["outputs"]]
        if t!=dst:outs.reverse()
        assert replay(4,gates,outs)==(dst,FULL^dst)
        return {"gates":gates,"outputs":outs}
    return None

def run(mirror):
    git=["git","--git-dir="+str(mirror)]
    rev=subprocess.check_output(git+["rev-parse","refs/remotes/upstream/main"],text=True).strip()
    paths=subprocess.check_output(git+["ls-tree","-r","--name-only",rev,"lean/PEqualNP/Outside"],text=True).splitlines()
    records=[]
    for p in paths:
        if not re.search(r"/L_clb_\d+\.lean$",p):continue
        src=subprocess.check_output(git+["show",rev+":"+p],text=True)
        # Conservative language filter. No external proof scripts are executed.
        if re.search(r"[\u0400-\u052f]",src):continue
        th=[m for m in THEOREM.finditer(src) if m[1]+".lean"==Path(p).name]
        if not th:continue
        parsed=parse(th[-1][2])
        if not parsed:continue
        mask,bound,negative=parsed
        w=None if negative else audit_literal(src,mask,bound)
        records.append(dict(path=p,blob=subprocess.check_output(git+["rev-parse",rev+":"+p],text=True).strip(),
                            mask=mask,bound=bound,negative=negative,canonical=canon(mask),witness=w))
    by=defaultdict(list)
    for r in records:by[r["canonical"]].append(r)
    return dict(revision=rev,records=records,classes=len(by))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mirror",type=Path);p.add_argument("out",type=Path);p.add_argument("--mask",type=int,default=862)
    a=p.parse_args();d=run(a.mirror)
    a.out.write_text(json.dumps(d,indent=2)+"\n")
    rows=d["records"];print("revision",d["revision"],"accepted",len(rows),"classes",d["classes"],"negative",sum(r["negative"] for r in rows),"audited",sum(r["witness"] is not None for r in rows))
    print("target class",canon(a.mask),[(r["path"],r["mask"],r["bound"],r["negative"]) for r in rows if r["canonical"]==canon(a.mask)])
    for r in sorted(rows,key=lambda r:r["bound"]):
        if r["canonical"]==canon(a.mask) and r["witness"] is not None:
            print("transport",r["path"],transport(r["mask"],a.mask,r["witness"]));break

if __name__=="__main__":main()
