"""Offline tests of certificate construction; does not invoke Lean or desk."""
import json
import unittest
from pathlib import Path
from engine import parse,bound,audit,build,witness

def gap(t):
    b=f"Nat.testBit {t} (∑ i : Fin 7, if x i then 2 ^ (i : ℕ) else 0)"
    return dict(id="L-meta-900000000",module="PEqualNP.Outside.L_meta_900000000",
                file="lean/PEqualNP/Outside/L_meta_900000000.lean",imports=["PEqualNP.Defs"],
                statement=f"∀ s : ℕ, PEqualNP.MetaComplexity.HasCircuitSize 7 (fun x : Fin 7 → Bool => {b}) s → ∃ C : PEqualNP.CircuitLowerBounds.Circuit, PEqualNP.MetaComplexity.Monotone2 C ∧ C.size ≤ s ∧ ∀ x : Fin 7 → Bool, C.eval (List.ofFn x) = {b}")

class Tests(unittest.TestCase):
    def test_parser(self):
        t=312040992813995857162936341478741377024
        g=gap(t);self.assertEqual(parse(g["statement"]),t)
        for x in [0,2**128-1,1,2**128]:
            self.assertIsNone(parse(gap(x)["statement"]))
        self.assertIsNone(parse(g["statement"].replace("Fin 7","Fin 6",1)))
        self.assertIsNone(parse(g["statement"].replace(str(t),str(t+1),1)))

    def test_replay_and_certificate(self):
        rows=json.loads((Path(__file__).parent/"evidence.json").read_text())["examples"]
        for r in rows:
            t=r["table"];g=gap(t);w=r["witness"]
            self.assertEqual(bound(t)[0],r["binary_floor"])
            self.assertTrue(audit(t,*w))
            data,digest=build(g,w)
            self.assertIn(b"lemma binary_lt",data)
            self.assertEqual(len(digest),64)
            with self.assertRaises(ValueError):
                build(dict(g,module="wrong"),w)
            with self.assertRaises(ValueError):
                build(g,(w[0],-1))
            with self.assertRaises(ValueError):
                build(g,(w[0]+[["and",[0,0]]]*3,w[1]))

    def test_synthesis(self):
        t=312040992813995857162936341478741377024
        w=witness(t,1.2)
        self.assertIsNotNone(w)
        self.assertTrue(audit(t,*w))

if __name__=="__main__":unittest.main()
