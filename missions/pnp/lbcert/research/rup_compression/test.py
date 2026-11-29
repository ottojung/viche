"""Independent replay, strict generator and small SAT regressions."""
import json
from pathlib import Path
import sys
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[4]))
from missions.pnp import validate
from replay import php, verify, prune, strengthen
from emit import generate
from sat import Encode
import random

STMT=("∃ ρ : List (PEqualNP.ProofComplexity.Clause (Fin (4 + 1) × Fin 4)), "
      "PEqualNP.Search.IsRUPRun (PEqualNP.ProofComplexity.PHP (4 + 1) 4) ρ ∧ "
      "(∅ : PEqualNP.ProofComplexity.Clause (Fin (4 + 1) × Fin 4)) ∈ ρ ∧ ρ.length ≤ 24")
GID="L-meta-9250"
MOD="PEqualNP.Outside.L_meta_9250"

class Research(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((HERE/"seed-9250.json").read_text())
        self.proof=[frozenset(c) for c in self.data["clauses"]]
        self.base=php(5,4)

    def test_seed_and_strengthening(self):
        self.assertTrue(verify(self.base,self.proof,20))
        self.assertFalse(verify(self.base,[frozenset()],20))
        rng=random.Random(42)
        q=prune(self.base,strengthen(self.base,self.proof,rng),20,rng)
        self.assertTrue(verify(self.base,q,20))
        self.assertLessEqual(len(q),20)

    def test_static_emission(self):
        s=generate(GID,STMT,self.data)
        self.assertIsNotNone(s)
        validate.validate({"id":GID,"module":MOD,"file":"lean/PEqualNP/Outside/L_meta_9250.lean",
                           "statement":STMT,"imports":["Mathlib","PEqualNP.Defs"]},s.encode())
        self.assertIsNone(generate(GID,STMT.replace("≤ 24","≤ 12"),self.data))
        self.assertIsNone(generate(GID,"¬ ("+STMT+")",self.data))
        self.assertIsNone(generate(GID,STMT,dict(self.data,clauses=[[]])))

    def test_sat_small(self):
        self.assertIs(Encode(3,2,1,3).solve(10000)[0],False)
        res,p=Encode(3,2,2,3).solve(10000)
        self.assertIs(res,True)
        self.assertTrue(verify(php(3,2),p,6))
        d=Encode(3,2,2,3)
        for i in range(2):d.pin_trace(i,p)
        self.assertIs(d.solve(10000)[0],True)

if __name__=="__main__":unittest.main()
