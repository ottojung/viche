"""Controls for the critical-pair orientation regression."""
import json
from pathlib import Path
import random
import sys
import unittest
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[4]))
from missions.pnp import validate
import gen

def stmt(hi,lo):
    fn=f"Nat.testBit ({hi} * 2 ^ 32 + {lo}) (∑ i : Fin 6, if x i then 2 ^ (i : ℕ) else 0)"
    return ("¬ (∀ s : ℕ, PEqualNP.MetaComplexity.HasCircuitSize 6 "
            f"(fun x : Fin 6 → Bool => {fn}) s → ∃ C : PEqualNP.CircuitLowerBounds.Circuit, "
            "PEqualNP.MetaComplexity.Monotone2 C ∧ C.size ≤ s ∧ "
            f"∀ x : Fin 6 → Bool, C.eval (List.ofFn x) = {fn})")

def brute(t):
    return any(x&~y==0 and t>>x&1 and not t>>y&1 for x in range(64) for y in range(64))

class Controls(unittest.TestCase):
    def test_production_failure_fixtures(self):
        for r in json.loads((HERE/"rejected.json").read_text()):
            p=gen.parse(r["statement"])
            self.assertIsNotNone(p)
            self.assertFalse(brute(p[1]))
            self.assertFalse(gen.matches(r["statement"]))
            self.assertIsNone(gen.generate(r["gid"],r["statement"]))

    def test_monotone_and_random(self):
        rng=random.Random(42)
        for _ in range(128):
            minimal=[rng.randrange(64) for i in range(rng.randrange(1,12))]
            t=sum(int(any(a&x==a for a in minimal))<<x for x in range(64))
            self.assertIsNone(gen.critical_pair(t))
        for _ in range(128):
            t=rng.getrandbits(64)
            pair=gen.critical_pair(t)
            self.assertEqual(pair is not None,brute(t))
            if pair:
                x,y=pair
                self.assertEqual(x&~y,0)
                self.assertTrue(t>>x&1)
                self.assertFalse(t>>y&1)

    def test_arithmetic_and_shape(self):
        self.assertEqual(gen.parse(stmt(1,1<<32))[1],1<<33)
        self.assertIsNone(gen.parse(stmt(0,1).replace("∧ C.size ≤ s","∧ C.size ≤ 0")))
        self.assertFalse(gen.matches(stmt(0,0)))

    def test_audits_and_static_emission(self):
        for t in [0,1,0x5555555555555555,0xaaaaaaaaaaaaaaaa,0xffffffffffffffff,0x123456789abcdef0]:
            w,o=gen.synthesize(t)
            self.assertTrue(gen.audit(t,w,o))
        self.assertFalse(gen.audit(0,[( "not",(99,))],6))
        s=stmt(0,1)
        out=gen.generate("L-meta-1",s)
        self.assertIn("exact Bool.false_ne_true (hmono rfl)",out)
        self.assertNotIn("Gate.mk",out)
        validate.validate({"id":"L-meta-1","module":"PEqualNP.Outside.L_meta_1",
                           "file":"lean/PEqualNP/Outside/L_meta_1.lean","statement":s,
                           "imports":["Mathlib","PEqualNP.Defs"]},out.encode())
if __name__=="__main__":unittest.main()
