"""Reject demonstrably invalid witnesses in the historical rowsrep template.

This is a numerical sanity check, not a Lean proof or general Lean parser.
Only the exact literal AND/OR witness and direct refine template are covered.
Unrecognized proof shapes remain subject to the ordinary validator/checker.
"""
import re

STMT = re.compile(
    r"∃ C : PEqualNP\.CircuitLowerBounds\.Circuit, "
    r"PEqualNP\.MetaComplexity\.FanInTwo C ∧ C\.size ≤ (\d+) ∧ "
    r"PEqualNP\.Represents\.Represents \(fun u v : Fin (\d+) => "
    r"\(\(\[(.*?)\] : List ℕ\)\.getD u\.val 0\)\.testBit v\.val\) C")
GATE = re.compile(r"\((true|false),\s*(\d+),\s*(\d+)\)")
SHAPE = re.compile(
    r"namespace ([A-Za-z0-9_.]+)\s+"
    r"open PEqualNP\.CircuitLowerBounds PEqualNP\.MetaComplexity\s+"
    r"def asGate \(t : Bool × Nat × Nat\) : Gate :=\s*"
    r"⟨if t\.1 then \.or else \.and, \[t\.2\.1,t\.2\.2\]⟩\s+"
    r"def codes : List \(Bool × Nat × Nat\) := \[(.*?)\]\s+"
    r"def circuit : Circuit := ⟨codes\.map asGate, (\d+)⟩\s+"
    r"lemma fan : FanInTwo circuit := by\s+"
    r"intro g hg\s+"
    r"obtain ⟨⟨b,i,j⟩, _, rfl⟩ := List\.mem_map\.mp "
    r"\(show g ∈ codes\.map asGate from hg\)\s+"
    r"cases b <;> simp \[asGate\]\s+end \1", re.S)


def issue(statement, module, code):
    """Return a reason for a bad known witness, or None (including unknown)."""
    s = STMT.fullmatch(" ".join(statement.split()))
    if not s:
        return None
    body = SHAPE.search(code)
    if not body or body[1] != module + "_aux":
        return None
    aux = re.escape(body[1])
    proof = re.search(r"theorem\s+" + re.escape(module) +
                      r"\s*:.*?:=\s*by\s+refine ⟨" + aux +
                      r"\.circuit, " + aux +
                      r"\.fan, by decide \+kernel, by decide \+kernel⟩\s*$",
                      code, re.S)
    if not proof:
        return None
    # Do not infer anything about unknown expressions or duplicate definitions.
    if len(re.findall(r"\bdef\s+(?:asGate|codes|circuit)\b", code)) != 3:
        return None
    if any(len(x) > 9 for x in (s[1], s[2], body[3])):
        return None
    bound, n = int(s[1]), int(s[2])
    if not 1 <= n <= 256:
        return None
    fields = [v.strip() for v in s[3].split(",")]
    if len(fields) != n or any(not re.fullmatch(r"0x[0-9a-fA-F]+|[0-9]+", v)
                               or len(v) > 100 for v in fields):
        return None
    rows = [int(v,16) if v.startswith("0x") else int(v) for v in fields]
    raw = body[2].strip()
    gates = list(GATE.finditer(raw))
    if re.sub(r"\s+","",",".join(m[0] for m in gates)) != re.sub(r"\s+","",raw):
        return None
    if len(gates) > bound:
        return f"literal matrix witness has {len(gates)} gates, bound {bound}"
    if len(gates) > 4096:
        return None
    wires = [((1 << n)-1) << (i*n) for i in range(n)]
    wires += [sum(1 << (i*n+j) for i in range(n)) for j in range(n)]
    for g in gates:
        if len(g[2]) > 9 or len(g[3]) > 9:
            return None
        a,b = int(g[2]),int(g[3])
        if max(a,b) >= len(wires):
            # Lean's default value for a missing wire is not assumed here.
            return None
        wires.append(wires[a] | wires[b] if g[1]=="true" else wires[a] & wires[b])
    out = int(body[3])
    if out >= len(wires):
        return None
    target = sum((v & ((1<<n)-1)) << (i*n) for i,v in enumerate(rows))
    if wires[out] != target:
        return "literal matrix witness disagrees with the one-hot truth table"
    return None
