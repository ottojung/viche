"""Extract numeric graph witnesses from pinned public accepted proofs; audit all rows."""
import collections
import json
from pathlib import Path
import re
import subprocess
import sys

GATE = re.compile(r"⟨\s*(?:GateOp)?\.(and|or)\s*,\s*\[\s*(\d+)\s*,\s*(\d+)\s*\]\s*⟩")
DECL = re.compile(r"(?m)^(?:private )?def\s+\w+\s*:\s*(?:List (?:PEqualNP\.CircuitLowerBounds\.)?Gate|(?:PEqualNP\.CircuitLowerBounds\.)?Circuit)\s*:=\s*(?:⟨\s*)?\[((?:\s*⟨[^⟩]+⟩\s*,?)+)\]\s*(?:,\s*(\d+)\s*⟩)?")
EDGE = re.compile(r"\(\[([0-9, ]+)\] : List ℕ\)\.length / 2")
ROOTS = [sum(1<<r for r in range(256) if r>>i&1) for i in range(8)]


def edges(stmt):
    if not stmt.lstrip().startswith("∀ (gates : List PEqualNP.CircuitLowerBounds.Gate)") or "∀ x : Fin 8 → Bool" not in stmt or "gates'.length ≤ gates.length" not in stmt:
        return None
    m=EDGE.search(stmt)
    if not m:return None
    nums=[int(x) for x in m[1].split(",")]
    if not nums or len(nums)%2:return None
    es=sorted(tuple(sorted(pair)) for pair in zip(nums[::2],nums[1::2]))
    return es if len(set(es))==len(es) and all(0<=a<b<8 for a,b in es) else None


def evaluate(gates,out):
    v=ROOTS[:]
    for i,(op,a,b) in enumerate(gates):
        if not 0<=a<8+i or not 0<=b<8+i or op not in (0,1):
            raise ValueError("invalid circuit")
        v.append(v[a]|v[b] if op else v[a]&v[b])
    if not 0<=out<len(v):raise ValueError("invalid output")
    return v[out]


def target(es):
    return sum(1<<r for r in range(256) if any(r>>a&1 and r>>b&1 for a,b in es))


def compact(gates,out):
    use=set()
    def visit(i):
        if i<8 or i in use:return
        use.add(i)
        _,a,b=gates[i-8]
        visit(a);visit(b)
    visit(out)
    remap={i:i for i in range(8)}
    result=[]
    for i in sorted(use):
        op,a,b=gates[i-8]
        remap[i]=8+len(result)
        result.append((op,remap[a],remap[b]))
    return result


def extract(mirror,ref,count):
    git=["git","--git-dir="+mirror]
    head=subprocess.check_output(git+["rev-parse",ref],text=True).strip()
    commits=subprocess.check_output(git+["log","-n",str(count),"--format=%H%x09%s",head],text=True).splitlines()
    seen=set();rows=[]
    with subprocess.Popen(git+["cat-file","--batch"],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as p:
        for line in commits:
            c,s=line.split("\t",1);m=re.search(r"\bL-meta-(\d+)\b",s)
            if not m or m[1] in seen:continue
            seen.add(m[1])
            n=m[1];mod="PEqualNP.Outside.L_meta_"+n
            p.stdin.write((c+":lean/"+mod.replace(".","/")+".lean\n").encode());p.stdin.flush()
            h=p.stdout.readline().split()
            if len(h)!=3 or h[1]!=b"blob":continue
            raw=p.stdout.read(int(h[2]));p.stdout.read(1)
            if len(raw)>512*1024:continue
            src=raw.decode("utf-8","replace")
            # Do not rely on sources containing Cyrillic text.
            if re.search(r"[\u0400-\u052f]",src):continue
            st=re.search(r"(?ms)^theorem "+re.escape(mod)+r"\s*:\s*(.*?)\s*:=",src)
            if not st:continue
            es=edges(" ".join(st[1].split()))
            if not es:continue
            aim=target(es);best=None
            for d in DECL.finditer(src):
                gs=[(int(op=="or"),int(a),int(b)) for op,a,b in GATE.findall(d[1])]
                if not 0<len(gs)<=24:continue
                # Reject unparsed gates, not merely partially matching data.
                if d[1].count("⟨")!=len(gs):continue
                out=int(d[2]) if d[2] else 7+len(gs)
                try:
                    if evaluate(gs,out)!=aim:continue
                    gs=compact(gs,out)
                    if not gs or evaluate(gs,7+len(gs))!=aim:continue
                except (ValueError,IndexError):continue
                if best is None or len(gs)<len(best):best=gs
            if best:
                rows.append({"id":"L-meta-"+n,"commit":c,"blob":h[0].decode(),"edges":es,"gates":best})
        p.stdin.close();p.wait()
    return head,rows


if __name__=="__main__":
    h,rows=extract(sys.argv[1],sys.argv[2],int(sys.argv[4]))
    Path(sys.argv[3]).write_text(json.dumps({"revision":h,"rows":rows},indent=2)+"\n")
    print(h,"audited accepted circuit seeds",len(rows),collections.Counter(len(r["gates"]) for r in rows))
