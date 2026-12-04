"""Emit a transparent UPForces derivation from an independently replayed trace.

Historical controls only, not a posting plugin or kernel receipt.
The proof shape follows public accepted L-meta-9250 (Apache-2.0).
"""
import json
from pathlib import Path
import re
import sys
from replay import php, verify

SHAPE=re.compile(
    r"∃ ρ : List \(PEqualNP\.ProofComplexity\.Clause "
    r"\(Fin \((\d+) \+ 1\) × Fin \1\)\), "
    r"PEqualNP\.Search\.IsRUPRun \(PEqualNP\.ProofComplexity\.PHP "
    r"\(\1 \+ 1\) \1\) ρ ∧ "
    r"\(∅ : PEqualNP\.ProofComplexity\.Clause \(Fin \(\1 \+ 1\) × Fin \1\)\) ∈ ρ ∧ ρ\.length ≤ (\d+)"
)

def literal(l,h):
    p,q=divmod(abs(l)-1,h)
    return f"(({p}, {q}), {'true' if l>0 else 'false'})"

def clause(c,h):
    return "({"+", ".join(literal(l,h) for l in sorted(c))+"} : Clause VV)" if c else "(∅ : Clause VV)"

def trace(base,learned,c):
    known=set(-l for l in c)
    steps=[]
    allc=base+learned
    while True:
        changed=False
        for i,d in enumerate(allc):
            if known.intersection(d):continue
            rem=[l for l in sorted(d) if -l not in known]
            if not rem:return steps,i
            if len(rem)==1:
                l=rem[0];steps.append((l,i));known.add(l);changed=True
        if not changed:raise ValueError("not RUP")

def mem(i,base,learned,h):
    if i<len(base):
        c=base[i]
        if i<h+1:
            return f"(Set.mem_union_left _ (Set.mem_union_left _ ⟨{i}, by decide⟩))"
        a,b=sorted(abs(l)-1 for l in c)
        p,j=divmod(a,h);q,k=divmod(b,h)
        assert j==k and p!=q
        return f"(Set.mem_union_left _ (Set.mem_union_right _ ⟨{p}, {q}, {j}, by decide, by decide⟩))"
    j=i-len(base);n=len(learned)
    assert 0<=j<n
    expr="(List.Mem.head _)"
    for _ in range(n-j-1):expr=f"(List.mem_cons_of_mem _ {expr})"
    return f"(Set.mem_union_right _ (show c{j} ∈ p{n-1} from {expr}))"

def branch(c,h,skip=None):
    s=sorted(c)
    if not s: return ["    simp at hl"]
    # Named clauses are unfolded by the caller.
    result=["    simp only [Finset.mem_insert, Finset.mem_singleton] at hl"]
    if len(s)==1:
        result.append("    subst l")
        result.append("    exact "+("absurd rfl hne" if s[0]==skip else name(-s[0])))
    else:
        result.append("    rcases hl with "+" | ".join("rfl" for _ in s))
        for l in s:
            result.append("    · exact "+("absurd rfl hne" if l==skip else name(-l)))
    return result

def name(l):return "f_"+("p" if l>0 else "n")+str(abs(l))

def generate(gid,statement,data):
    stmt=" ".join(statement.split())
    m=SHAPE.fullmatch(stmt)
    if not m or not re.fullmatch(r"L-meta-\d+",gid):return None
    h,k=map(int,m.groups());n=h+1
    if not 1<=h<=6 or (data["pigeons"],data["holes"])!=(n,h):return None
    proof=[frozenset(c) for c in data["clauses"]]
    base=php(n,h)
    if len(proof)>k or not verify(base,proof,n*h):return None
    mod="PEqualNP.Outside."+gid.replace("-","_")
    out=["import Mathlib","import PEqualNP.Defs","",f"namespace {mod}",
         "open PEqualNP.ProofComplexity PEqualNP.Search","",
         f"abbrev VV : Type := Fin ({h} + 1) × Fin {h}",""]
    for i,c in enumerate(proof):out.append(f"def c{i} : Clause VV := {clause(c,h)}")
    out.append("")
    for i in range(len(proof)):
        out.append(f"def p{i} : List (Clause VV) := "+("[c0]" if i==0 else f"c{i} :: p{i-1}"))
    for i,c in enumerate(proof):
        prior="([] : List (Clause VV))" if i==0 else f"p{i-1}"
        out+=["",f"def G{i} : Set (Clause VV) := PHP ({h} + 1) {h} ∪ {{D | D ∈ {prior}}}",
              f"def A{i} : Set (Literal VV) := negLit '' (↑c{i} : Set (Literal VV))",
              "", "set_option maxRecDepth 10000 in",
              f"lemma r{i} : IsRUP G{i} c{i} := by",
              f"  show ∃ D ∈ G{i}, ∀ l ∈ D, UPForces G{i} A{i} (negLit l)"]
        for l in sorted(c):
            out.append(f"  have {name(-l)} : UPForces G{i} A{i} {literal(-l,h)} := UPForces.hyp ⟨{literal(l,h)}, Finset.mem_coe.2 (by decide), rfl⟩")
        steps,conflict=trace(base,proof[:i],c)
        allc=base+proof[:i]
        def ref(j):return clause(allc[j],h) if j<len(base) else f"c{j-len(base)}"
        for l,j in steps:
            d=allc[j];r=ref(j)
            out += [f"  have {name(l)} : UPForces G{i} A{i} {literal(l,h)} := by",
                    f"    refine UPForces.unit (D := {r}) {mem(j,base,proof[:i],h)} (by decide) ?_",
                    "    intro l hl hne"]
            if j>=len(base):out.append(f"    unfold {r} at hl")
            out+=branch(d,h,l)
        j=conflict;r=ref(j)
        out += [f"  refine ⟨{r}, {mem(j,base,proof[:i],h)}, ?_⟩","  intro l hl"]
        if j>=len(base):out.append(f"  unfold {r} at hl")
        out += [l[2:] for l in branch(allc[j],h)]
        prev="IsRUPRun.nil" if i==0 else f"d{i-1}"
        out += ["",f"lemma d{i} : IsRUPRun (PHP ({h} + 1) {h}) p{i} := IsRUPRun.learn {prev} r{i}"]
    last=len(proof)-1
    out += ["",f"end {mod}","",f"theorem {mod} : {statement.strip()} := by",
            f"  exact ⟨{mod}.p{last}, {mod}.d{last}, List.Mem.head _, by decide⟩",""]
    return "\n".join(out)

def main():
    gid,stmt,data,out=sys.argv[1:]
    src=generate(gid,Path(stmt).read_text(),json.loads(Path(data).read_text()))
    if src is None:return 3
    Path(out).write_text(src)
    return 0
if __name__=="__main__":sys.exit(main())
