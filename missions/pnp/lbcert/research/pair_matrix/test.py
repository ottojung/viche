import unittest
import json
from pathlib import Path
from census import audit_literal,canon,parse,transport,TRANSFORMS,transform
from heuristic import search
from project import project_options,verify_charge
from sat import Encoding,replay

class PairTest(unittest.TestCase):
    def test_sat_control(self):
        r=Encoding(2,6,6).solve(10000)
        self.assertTrue(r["status"])
        self.assertEqual(replay(2,r["gates"],r["outputs"]),(6,9))

    def test_literal_and_transfer(self):
        g=[(0,0,4),(1,1,2),(1,9,3),(1,5,6),(1,11,7),(1,10,12)]
        # Pair 1 and complement: row 0 and col 0, or the union of
        # all other rows and all other columns.
        w={"gates":g,"outputs":[8,13]}
        self.assertEqual(replay(4,g,w["outputs"]),(1,65534))
        c,_=TRANSFORMS[71]
        m=transform(1,c)
        self.assertEqual(canon(m),canon(1))
        t=transport(1,65535^m,w)
        self.assertEqual(replay(4,t["gates"],t["outputs"]),(65535^m,m))
        src="["+", ".join("⟨."+("or" if op else "and")+", ["+str(a)+", "+str(b)+"]⟩" for op,a,b in g)+"]"
        self.assertIsNotNone(audit_literal(src,1,6))
        self.assertIsNone(audit_literal(src,1,5))

    def test_project(self):
        opts=list(project_options(854))
        self.assertTrue(any(x["projection"]==238 and x["charge"]==2 for x in opts))
        self.assertTrue(all(verify_charge(4,x["rows"],x["cols"],x["pairs"]) for x in opts))
        self.assertFalse(verify_charge(4,(0,1,2),(0,1,2),[(0,4)]))

    def test_heuristic(self):
        r=search(862,.25,4074)
        self.assertEqual(replay(4,r["gates"],r["outputs"]),(862,65535^862))

    def test_saved_evidence(self):
        root=Path(__file__).parent
        d=json.loads((root/"census-result.json").read_text())
        self.assertEqual(len(d["records"]),38)
        checked=0
        for r in d["records"]:
            w=r["witness"]
            if w is not None:
                self.assertEqual(replay(4,w["gates"],w["outputs"]),(r["mask"],65535^r["mask"]))
                self.assertLessEqual(len(w["gates"]),r["bound"])
                checked+=1
        self.assertEqual(checked,30)
        w=json.loads((root/"witness16.json").read_text())
        self.assertEqual(len(w["gates"]),16)
        self.assertEqual(replay(4,w["gates"],w["outputs"]),(862,65535^862))
        d=json.loads((root/"projections.json").read_text())
        for r in d["records"]:
            if r["status"] is True:
                self.assertEqual(replay(3,r["gates"],r["outputs"]),(r["mask"],511^r["mask"]))
        self.assertIsNone(json.loads((root/"sat15.json").read_text())["status"])

    def test_parse(self):
        st="¬ (∃ C : PEqualNP.CircuitLowerBounds.Circuit, PEqualNP.MetaComplexity.Monotone2 C ∧ C.size ≤ 13 ∧ C.output < 8 + C.size ∧ ∃ j : ℕ, j < 8 + C.size ∧ PEqualNP.Represents.Represents (fun u v : Fin 4 => (854 : ℕ).testBit (4 * u.val + v.val)) C ∧ PEqualNP.Represents.Represents (fun u v : Fin 4 => !((854 : ℕ).testBit (4 * u.val + v.val))) { C with output := j })"
        self.assertEqual(parse(st),(854,13,True))
        self.assertIsNone(parse(st.replace("!((854", "!((855")))

if __name__=="__main__":unittest.main()
