"""Offline nonmonotonicity certificates, not monotone complexity separation.

This prototype is intentionally outside the automatic generator directory.
Every accepted instance needs a genuine increasing input pair with decreasing
output, exact table arithmetic, and an independently replayed circuit.
"""
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
FN = r"Nat\.testBit \((?:(\d+) \* 2 \^ 32 \+ )?(\d+)\) \(∑ i : Fin 6, if x i then 2 \^ \(i : ℕ\) else 0\)"
HEAD = re.compile(
    r"^¬ \(∀ s : ℕ, PEqualNP\.MetaComplexity\.HasCircuitSize 6 \(fun x : Fin 6 → Bool => "
    r"(?P<fn>.+?)\) s → ∃ C : PEqualNP\.CircuitLowerBounds\.Circuit, "
    r"PEqualNP\.MetaComplexity\.Monotone2 C ∧ C\.size ≤ s ∧ "
    r"∀ x : Fin 6 → Bool, C\.eval \(List\.ofFn x\) = (?P=fn)\)$"
)

def parse(statement):
    m = HEAD.fullmatch(" ".join(statement.split()))
    if not m:
        return None
    fn = m.group("fn")
    f = re.fullmatch(FN, fn)
    if not f:
        return None
    hi, lo = map(int, (f[1] or "0", f[2]))
    # Nat addition is not bitwise OR. Only rows 0..63 can be queried.
    return fn, (hi * (1 << 32) + lo) & ((1 << 64) - 1)

def critical_pair(table):
    # A cover relation is sufficient: every comparable pair is connected
    # by single-bit increases. Crucially x is the SMALLER input.
    for x in range(64):
        if not (table >> x) & 1:
            continue
        for i in range(6):
            y = x | (1 << i)
            if x != y and not (table >> y) & 1:
                return x, y
    return None

def matches(statement):
    p = parse(statement)
    return p is not None and critical_pair(p[1]) is not None

class Builder:
    def __init__(self):
        self.gates = []
        self.memo = {}
    def add(self, op, *args):
        if op in ("and", "or"):
            args = tuple(sorted(args))
            if len(args) == 2 and args[0] == args[1]:
                return args[0]
        key = op, args
        if key not in self.memo:
            self.memo[key] = 6 + len(self.gates)
            self.gates.append(key)
        return self.memo[key]
    def dnf(self, table):
        terms = []
        for mask in range(64):
            if not (table >> mask) & 1:
                continue
            ls = [i if mask >> i & 1 else self.add("not", i) for i in range(6)]
            out = ls[0]
            for x in ls[1:]:
                out = self.add("and", out, x)
            terms.append(out)
        if not terms:
            return self.add("or")
        out = terms[0]
        for x in terms[1:]:
            out = self.add("or", out, x)
        return out
    def shannon(self, table, order):
        cache = {}
        def rec(rows, depth):
            key = rows, depth
            if key in cache:
                return cache[key]
            if not any(rows):
                ret = self.add("or")
            elif all(rows):
                ret = self.add("and")
            else:
                v = order[depth]
                a, b = rows[::2], rows[1::2]
                if a == b:
                    ret = rec(a, depth+1)
                elif not any(a):
                    ret = self.add("and", v, rec(b, depth+1))
                elif not any(b):
                    ret = self.add("and", self.add("not", v), rec(a, depth+1))
                elif all(a):
                    ret = self.add("or", self.add("not", v), rec(b, depth+1))
                elif all(b):
                    ret = self.add("or", v, rec(a, depth+1))
                else:
                    ret = self.add("or", self.add("and", self.add("not", v), rec(a, depth+1)),
                                   self.add("and", v, rec(b, depth+1)))
            cache[key] = ret
            return ret
        rows = tuple((table >> sum(((j >> i) & 1) << v for i, v in enumerate(order))) & 1
                     for j in range(64))
        return rec(rows, 0)

def synthesize(table):
    b = Builder()
    out = b.dnf(table)
    best = b.gates, out
    import itertools
    # All variable orders, bounded at 6!; use for offline certificates.
    for order in itertools.permutations(range(6)):
        b = Builder()
        out = b.shannon(table, order)
        if len(b.gates) < len(best[0]):
            best = b.gates, out
    return best

def audit(table, gates, out):
    for mask in range(64):
        w = [bool(mask >> i & 1) for i in range(6)]
        for op, args in gates:
            if any(type(a) is not int or not 0 <= a < len(w) for a in args):
                return False
            if op in ("and", "or") and len(args) <= 2:
                val = all(w[a] for a in args) if op == "and" else any(w[a] for a in args)
            elif op == "not" and len(args) == 1:
                val = not w[args[0]]
            else:
                return False
            w.append(val)
        if type(out) is not int or not 0 <= out < len(w) or w[out] != bool(table >> mask & 1):
            return False
    return True

def vec(mask):
    return "![" + ", ".join("true" if mask >> i & 1 else "false" for i in range(6)) + "]"

def generate(gid, statement):
    p = parse(statement)
    if p is None or not re.fullmatch(r"L-meta-\d+", gid):
        return None
    fn, table = p
    pair = critical_pair(table)
    if pair is None:
        return None
    x, y = pair
    if x & ~y or not table >> x & 1 or table >> y & 1:
        raise ValueError("invalid monotonicity pair")
    gates, out = synthesize(table)
    if not audit(table, gates, out):
        raise ValueError("invalid circuit")
    mod = "PEqualNP.Outside." + gid.replace("-", "_")
    aux = mod + "_aux"
    helpers = (HERE / "helpers.lean").read_text().strip().replace("PEqualNP.Outside._AUX_", aux)
    # Do not depend on open declarations from a closed namespace.
    gl = ",\n    ".join("⟨." + op + ", [" + ", ".join(map(str,args)) + "]⟩" for op,args in gates)
    alts = " | ".join(["rfl"] * len(gates))
    fit = ("  intro g hg\n  simp [witness] at hg\n  rcases hg with " + alts + " <;> simp"
           if gates else "  intro g hg\n  simp [witness] at hg")
    return f"""import Mathlib
import PEqualNP.Defs

{helpers}

namespace {aux}
open PEqualNP.CircuitLowerBounds PEqualNP.MetaComplexity

def target (x : Fin 6 → Bool) : Bool := {fn}

def witness : Circuit := ⟨[
    {gl}
  ], {out}⟩

lemma fan : FanInTwo witness := by
{fit}

set_option maxRecDepth 100000 in
set_option maxHeartbeats 0 in
lemma evalw : ∀ x : Fin 6 → Bool, witness.eval (List.ofFn x) = target x := by
  decide +kernel

end {aux}

theorem {mod} : {statement.strip()} := by
  intro h
  let xv : Fin 6 → Bool := {vec(x)}
  let yv : Fin 6 → Bool := {vec(y)}
  have hhas : PEqualNP.MetaComplexity.HasCircuitSize 6
      (fun x : Fin 6 → Bool => {fn}) {aux}.witness.size := by
    exact ⟨{aux}.witness, {aux}.fan, le_rfl, {aux}.evalw⟩
  obtain ⟨C, hm, _hs, hc⟩ := h {aux}.witness.size hhas
  have hmono := {aux}.eval_mono C hm xv yv (by decide)
  have hx : (fun x : Fin 6 → Bool => {fn}) xv = true := by decide
  have hy : (fun x : Fin 6 → Bool => {fn}) yv = false := by decide
  rw [hc xv, hc yv, hx, hy] at hmono
  exact Bool.false_ne_true (hmono rfl)
"""

def main():
    gid, src, dst = sys.argv[1:]
    result = generate(gid, Path(src).read_text())
    if result is None:
        return 3
    Path(dst).write_text(result)
    return 0
if __name__ == "__main__":
    sys.exit(main())
