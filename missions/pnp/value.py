"""Value packet binding; the acquired desk template is the only authority.

Before binding, no Lean module or candidate path exists. Once bound, the
same lease cannot change k. Reacquisition resets the binding. This module
never contacts the desk, compiles or publishes.
"""
import re
import unicodedata

from . import config, state, support

TOKEN = "@@VALUE@@"
ID = re.compile(r"L-[a-z]+-\d+")
# Guard follows the public tools/pnp.sh statement/value guards, adapted
# from open-goat/pequalnp-proofs (Apache-2.0).
FORBIDDEN = set(("by by_elab run_tac run_cmd run_elab run_meta native_decide native unsafe implemented_by extern initialize builtin_initialize "
 "macro macro_rules syntax elab elab_rules notation notation3 infix infixl infixr prefix postfix def theorem lemma example abbrev instance axiom opaque "
 "structure class inductive attribute set_option open import namespace section end mutual deriving simproc dsimproc termination_by decreasing_by "
 "Lean IO EIO BaseIO System reduceBool reduceNat ofReduceBool ofReduceNat evalExpr unsafeIO unsafeBaseIO unsafeEIO unsafeCast").split())
CLOSE = {"(":")","[":"]","{":"}","⟨":"⟩","⦃":"⦄","⟦":"⟧","‹":"›"}


def statement_guard(s):
    if not isinstance(s,str) or not s.strip() or len(s)>20000:
        raise ValueError("empty or oversized value statement")
    flat=s.replace("\n"," ")
    if re.search(r'[#"`$«»]|--|/-|-/|@\[|[A-Za-z0-9_]%',flat):
        raise ValueError("unsafe value statement syntax")
    if any(unicodedata.category(c) in ("Cc","Cf","Zl","Zp","Co") for c in flat):
        raise ValueError("unsafe value statement character")
    stack=[]
    for i,c in enumerate(flat):
        if c=="'" and (i==0 or not(flat[i-1].isalnum() or flat[i-1] in "_'!?")):
            raise ValueError("character literal in value statement")
        if c in CLOSE:stack.append(CLOSE[c])
        elif c in CLOSE.values() and (not stack or stack.pop()!=c):
            raise ValueError("unbalanced value statement")
    if stack or FORBIDDEN.intersection(re.findall(r"[A-Za-z_][A-Za-z0-9_'!?]*",flat)):
        raise ValueError("unsafe value statement term")


def file_for(gid,k):
    if not isinstance(gid,str) or not ID.fullmatch(gid):
        raise ValueError("invalid value unit id")
    return "lean/PEqualNP/Outside/V_"+gid[2:].replace("-","_")+"__k"+str(k)+".lean"


def packet(gap):
    """Return a minimal immutable copy, refusing malformed wire metadata."""
    gid=gap.get("id"); t=gap.get("template")
    holes=gap.get("value_holes"); vmax=gap.get("value_max")
    imports=gap.get("imports") or []
    if gap.get("kind")!="value" or not isinstance(t,str) or not 0<len(t)<=20000:
        raise ValueError("invalid value template")
    if type(holes) is not int or not 1<=holes<=16 or type(vmax) is not int or not 0<=vmax<=9999:
        raise ValueError("invalid value limits")
    if gap.get("file_form")!=file_for(gid,"<k>"):
        raise ValueError("invalid value filename form")
    if not isinstance(imports,list) or any(not isinstance(i,str) or not re.fullmatch(r"(PEqualNP|Mathlib)(\.[A-Za-z0-9_]+)*",i) for i in imports):
        raise ValueError("invalid value imports")
    parts=t.split(TOKEN)
    if len(parts)!=holes+1 or "@@" in "".join(parts):
        raise ValueError("invalid hole count")
    for i in range(holes):
        before=parts[i][-1:] or (" " if i==0 else "")
        after=parts[i+1][:1] or (" " if i+1==holes else "")
        if before not in (" ","\n","(") or after not in (" ","\n",")"):
            raise ValueError("value hole must be a whole term")
    statement_guard("0".join(parts))
    return dict(id=gid,kind="value",template=t,value_holes=holes,value_max=vmax,
                file_form=gap["file_form"],imports=list(imports))


def concrete(p,k):
    p=packet(p)
    if type(k) is not int or not 0<=k<=p["value_max"]:
        raise ValueError("value outside acquired range")
    statement=p["template"].replace(TOKEN,str(k))
    statement_guard(statement)
    path=file_for(p["id"],k)
    return dict(statement=statement,path=path,module=path[5:-5].replace("/","."),value=k)


# Only the exact acquired monotone readback matrix statement is supported.
# Never infer mathematical constraints from a title or a substring.
_MATRIX_EXACT = re.compile(
    r"\(∃ C : PEqualNP\.CircuitLowerBounds\.Circuit, PEqualNP\.MetaComplexity\.Monotone2 C ∧ "
    r"PEqualNP\.MetaComplexity\.NestedCover\.ReadsBack (\d+) C ∧ C\.size ≤ @@VALUE@@ ∧ "
    r"PEqualNP\.Represents\.Represents \(fun \(i : Fin (\d+)\) \(j : Fin (\d+)\) => Nat\.testBit (\d+) \(\3 \* i\.val \+ j\.val\)\) C\) ∧ "
    r"\(∀ C : PEqualNP\.CircuitLowerBounds\.Circuit, PEqualNP\.MetaComplexity\.Monotone2 C → "
    r"PEqualNP\.MetaComplexity\.NestedCover\.ReadsBack \1 C → "
    r"PEqualNP\.Represents\.Represents \(fun \(i : Fin \2\) \(j : Fin \3\) => Nat\.testBit \4 \(\3 \* i\.val \+ j\.val\)\) C → @@VALUE@@ ≤ C\.size\)"
)

def structural_floor(p):
    """Conservative necessary-input bound, not an exact-value oracle.

    A positive cell in a nonfull column forces its row selector into
    the output cone: without that selector, the positive input is
    coordinatewise <= a negative input in the same column. A monotone
    circuit cannot distinguish them in the required direction. The
    analogous argument forces column selectors. A connected cone
    with d distinct input leaves and fan-in <=2 has at least d-1 gates,
    even with sharing, constants, repeated operands and unary gates.
    """
    m = _MATRIX_EXACT.fullmatch(" ".join(p["template"].split()))
    if not m or p.get("value_holes") != 2:
        return None
    # Bound conversion and work; unfamiliar/oversize shapes are unchanged.
    if any(len(x)>20 for x in m.groups()):
        return None
    wires,n,c,t=map(int,m.groups())
    if not (1<=n<=8 and 1<=c<=8 and wires==n+c and t < 1<<(n*c)):
        return None
    rows=[(t>>(i*c))&((1<<c)-1) for i in range(n)]
    cols=[sum(((r>>j)&1)<<i for i,r in enumerate(rows)) for j in range(c)]
    nr=sum(any((r>>j)&1 and cols[j]!=(1<<n)-1 for j in range(c)) for r in rows)
    nc=sum(any((v>>i)&1 and rows[i]!=(1<<c)-1 for i in range(n)) for v in cols)
    return max(0,nr+nc-1)


def unbound(rec):
    return bool(rec.get("value_packet") and rec.get("value") is None)


def bind(gid,lease,k,expected_lane=None):
    """Exact one-way binding, fenced by live lease under the normal state lock."""
    with state.lock(gid):
        rec=state.load(gid)
        if not support.active(rec) or rec.get("lease")!=lease or not rec.get("value_packet"):
            raise ValueError("live value assignment required")
        if expected_lane is not None and rec.get("work_lane")!=expected_lane:
            raise ValueError("assignment lane changed")
        if rec.get("queued_lease") or rec.get("candidate_digest") or rec.get("intent") or rec.get("pr_number"):
            raise ValueError("publication owns the candidate")
        p=rec["value_packet"]
        if p.get("id")!=gid or p.get("imports")!=rec.get("imports"):
            raise ValueError("value packet identity changed")
        result=concrete(p,k)
        if rec.get("value") is not None:
            if any(rec.get(a)!=b for a,b in result.items()):
                raise ValueError("value already bound; cannot change it on this lease")
            return result
        floor=structural_floor(p)
        if floor is not None and k<floor:
            raise ValueError(f"value below necessary-input lower bound {floor}; remain unbound until justified")
        if rec.get("statement")!=p["template"] or rec.get("path") is not None or rec.get("module") is not None:
            raise ValueError("unbound value metadata changed")
        rec.update(result)
        state.save(rec)
        state.event(gid,"value_bound",{"value":k,"path":result["path"],"attempt":support.attempt(rec)})
        return result
