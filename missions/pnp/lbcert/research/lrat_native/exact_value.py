"""Research-only exact truth-table value certificates via LinkN2.

The witness and the ordered RUP proof are checked separately in Python.
A source candidate is not a Lean receipt. No desk or compiler operations.
"""
import re
from cert import replay, unpack
from encoding import enc2
from missions.pnp import value, validate

LINK="PEqualNP.Library.LRAT.LinkN2"
FUN=r"\(fun x : Fin (\d+) → Bool => \((\d+) : ℕ\)\.testBit \(PEqualNP\.MetaComplexity\.tableIndex x\)\)"
H="PEqualNP.MetaComplexity.HasCircuitSize "
PAT=re.compile(re.escape(H)+FUN+r" @@VALUE@@ ∧ ∀ t : ℕ, "+re.escape(H)+FUN+r" t → @@VALUE@@ ≤ t")

def parse(packet):
    p=value.packet(packet)
    m=PAT.fullmatch(" ".join(p["template"].split()))
    if not m or p["value_holes"]!=2:
        raise ValueError("unsupported exact table template")
    n,t,n2,t2=map(int,m.groups())
    if not 2<=n<=7 or n!=n2 or t!=t2 or not 0<=t<1<<(1<<n):
        raise ValueError("table mismatch or unsupported width")
    if not {"PEqualNP.Defs",LINK}<=set(p["imports"]):
        raise ValueError("missing allowed LinkN2 import")
    return p,n,t

def audit(n,t,gates,out):
    if type(out) is not int or not 0<=out<n+len(gates):
        return False
    full=(1<<(1<<n))-1
    w=[sum(1<<x for x in range(1<<n) if x>>i&1) for i in range(n)]
    for op,args in gates:
        if not isinstance(args,(list,tuple)) or any(type(i) is not int or not 0<=i<len(w) for i in args):
            return False
        if op=="not" and len(args)==1:w.append(full^w[args[0]])
        elif op=="and" and len(args)==2:w.append(w[args[0]]&w[args[1]])
        elif op=="or" and len(args)==2:w.append(w[args[0]]|w[args[1]])
        else:return False
    return w[out]==t

def formula(n,t,k,rows):
    if type(k) is not int or not 1<=k<=16 or not rows or len(set(rows))!=len(rows) or any(type(r) is not int or not 0<=r<1<<n for r in rows):
        raise ValueError("invalid bound or sample")
    return enc2(n,k-1,lambda r:bool(t>>r&1),rows)

def emit(packet,gates,out,cert):
    p,n,t=parse(packet);k=len(gates)
    if not audit(n,t,gates,out):
        raise ValueError("upper witness failed replay")
    if (cert["n"],cert["table"],cert["k"])!=(n,t,k):
        raise ValueError("certificate target mismatch")
    rows=cert["rows"];F=formula(n,t,k,rows)
    fk,w,words=cert["fk"],cert["width"],cert["words"]
    if any(not isinstance(a,str) or not re.fullmatch(r"0x[0-9a-f]+",a) for a in words):
        raise ValueError("malformed packed proof")
    if sum(map(len,words))>512*1024 or not replay(F,fk,unpack(w,[int(a,16) for a in words])):
        raise ValueError("oversize or invalid lower proof")
    exact=value.concrete(p,k);mod=exact["module"];root=mod+"_aux"
    gl=", ".join("⟨GateOp."+op+", ["+", ".join(map(str,args))+"]⟩" for op,args in gates)
    data=f"""import PEqualNP.Defs
import {LINK}

namespace {root}
open PEqualNP.CircuitLowerBounds PEqualNP.MetaComplexity PEqualNP.Library.LRAT

def target : Fin {n} → Bool := fun x => ({t} : ℕ).testBit (tableIndex x)
def rows : List ℕ := {rows}
def F : List (List ℕ) := LinkN.enc2 {n} {k-1} (LinkN.rowFun {n} target) rows
def fk : List ℕ := {fk}
def words : List ℕ := [
  """+",\n  ".join(words)+f"""]

set_option maxRecDepth 1000000 in
set_option maxHeartbeats 0 in
lemma unsat : ¬ FormulaSat F :=
  checkW_sound F fk {w} words (by decide +kernel)

lemma lower : ∀ s : ℕ, HasCircuitSize {n} target s → {k} ≤ s :=
  LinkN.size_of_unsat2 {n} {k-1} target rows (by decide +kernel) unsat

def witness : Circuit := ⟨[{gl}], {out}⟩

set_option maxRecDepth 100000 in
set_option maxHeartbeats 0 in
lemma upper : HasCircuitSize {n} target {k} := by
  refine ⟨witness, by simp [FanInTwo, witness], by decide, ?_⟩
  decide +kernel

end {root}

theorem {mod} : {exact['statement']} := by
  exact ⟨{root}.upper, {root}.lower⟩
"""
    data=data.encode()
    meta=dict(id=p["id"],file=exact["path"],module=mod,statement=exact["statement"],imports=p["imports"])
    return meta,data,validate.validate(meta,data)
