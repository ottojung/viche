"""Static Lean source emission, only when the desk explicitly permits imports.

No unbound compilation, no lease or publication. The upstream checker must
still confirm the exact Lean encoding and proof.
"""
import re
from cert import replay, unpack
from encoding import enc2, g_mask, rep_rows

RE=re.compile(r"¬ \(∃ C : PEqualNP\.CircuitLowerBounds\.Circuit, PEqualNP\.MetaComplexity\.FanInTwo C ∧ C\.size ≤ (\d+) ∧ PEqualNP\.Represents\.Represents \(fun u v : Fin (\d+) => \((\d+) : ℕ\)\.testBit \((\d+) \* u\.val \+ v\.val\)\) C\)")
CHECKER="PEqualNP.Library.LRAT.Checker"
PROMISE="PEqualNP.Library.LRAT.PromiseN"

def parse(statement):
    m=RE.fullmatch(" ".join(statement.split()))
    if not m:return None
    bound,n,mask,stride=map(int,m.groups())
    if not 2<=n<=6 or n!=stride or not 1<=bound<=12 or not 0<=mask<1<<(n*n):
        return None
    return n,n,mask,bound

def emit(meta,certificate):
    parsed=parse(meta["statement"])
    if not parsed:raise ValueError("unsupported statement")
    n,m,mask,bound=parsed
    imports=meta.get("imports") or []
    if not all(x in imports for x in ("PEqualNP.Defs",CHECKER,PROMISE)):
        raise ValueError("missing exact desk import permission")
    if not re.fullmatch(r"PEqualNP\.Outside\.L_meta_\d+",meta["module"]):
        raise ValueError("unsupported module")
    if tuple(certificate[k] for k in ("n","m","mask","bound"))!=parsed:
        raise ValueError("certificate target mismatch")
    rows=certificate.get("rows",rep_rows(n,m))
    if not rows or len(set(rows))!=len(rows) or not set(rows)<=set(rep_rows(n,m)):
        raise ValueError("invalid promised sample rows")
    F=enc2(n+m,bound,g_mask(n,m,mask),rows)
    fk=certificate["fk"];w=certificate["width"];words=certificate["words"]
    if type(w) is not int or not 1<=w<=64 or any(not isinstance(x,str) or not re.fullmatch(r"0x[0-9a-f]+",x) for x in words):
        raise ValueError("invalid packed words")
    if sum(map(len,words))>512*1024:raise ValueError("certificate exceeds source size limit")
    if not replay(F,fk,unpack(w,[int(x,16) for x in words])):
        raise ValueError("certificate failed independent replay")
    mod=meta["module"];aux=mod+"_aux"
    text=f"""import PEqualNP.Defs
import {CHECKER}
import {PROMISE}

namespace {aux}
open PEqualNP.Library.LRAT
def rows : List ℕ := {rows}
def F : List (List ℕ) := LinkN.enc2 {n+m} {bound} (Promise.gMask {n} {m} {mask}) rows
def fk : List ℕ := {fk}
def words : List ℕ := [
  """+",\n  ".join(words)+f"""]
set_option maxRecDepth 1000000 in
set_option maxHeartbeats 0 in
lemma unsat : ¬ FormulaSat F :=
  checkW_sound F fk {w} words (by decide +kernel)
end {aux}

open PEqualNP.CircuitLowerBounds PEqualNP.MetaComplexity PEqualNP.Represents PEqualNP.Library.LRAT
open {aux}

theorem {mod} : {meta['statement']} := by
  rintro ⟨C, hC, hs, hr⟩
  have hrow : ∀ r ∈ rows, r < 2 ^ {n+m} := by decide +kernel
  have hmem : ∀ r ∈ rows, ∃ (u : Fin {n}) (v : Fin {m}), Promise.repRow {n} u v = r := by decide +kernel
  have hl := PromiseN.promiseN_lower {n+m} {bound} (Promise.gMask {n} {m} {mask}) rows hrow unsat C hC (by
    intro r h
    obtain ⟨u, v, rfl⟩ := hmem r h
    rw [Promise.repRow_eq, hr, Promise.gMask_row])
  omega
"""
    data=text.encode()
    if len(data)>512*1024:raise ValueError("certificate exceeds source size limit")
    return data
