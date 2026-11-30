import os
import unittest
from pathlib import Path
from cert import solve
from exact_value import audit,emit,formula,parse,LINK

SOLVER=Path.home()/".elan/toolchains/leanprover--lean4---v4.36.0/bin/cadical"

def packet(n,t):
    f=f"(fun x : Fin {n} → Bool => ({t} : ℕ).testBit (PEqualNP.MetaComplexity.tableIndex x))"
    h="PEqualNP.MetaComplexity.HasCircuitSize "
    return dict(id="L-meta-12345",kind="value",value_max=20,value_holes=2,
                file_form="lean/PEqualNP/Outside/V_meta_12345__k<k>.lean",
                imports=["PEqualNP.Defs",LINK],template=h+f+" @@VALUE@@ ∧ ∀ t : ℕ, "+h+f+" t → @@VALUE@@ ≤ t")

class Tests(unittest.TestCase):
    def test_parse_and_audit(self):
        p=packet(3,128)
        self.assertEqual(parse(p)[1:],(3,128))
        self.assertTrue(audit(3,128,[("and",[0,1]),("and",[2,3])],4))
        self.assertFalse(audit(3,128,[("and",[0,3])],3))
        with self.assertRaises(ValueError):parse(dict(p,imports=["PEqualNP.Defs"]))
        with self.assertRaises(ValueError):formula(3,128,2,[0,8])
    @unittest.skipUnless(SOLVER.is_file(),"local solver not installed")
    def test_native(self):
        n,t,k=3,128,2
        rows=list(range(1<<n))
        cert,status=solve(formula(n,t,k,rows),SOLVER,10)
        self.assertEqual(status,"unsat")
        cert.update(n=n,table=t,k=k,rows=rows)
        p=packet(n,t);g=[("and",[0,1]),("and",[2,3])]
        m,data,d=emit(p,g,4,cert)
        self.assertEqual(m["module"],"PEqualNP.Outside.V_meta_12345__k2")
        self.assertIn(b"LinkN.size_of_unsat2",data)
        self.assertEqual(len(d),64)
        with self.assertRaises(ValueError):emit(p,g,4,dict(cert,table=129))
        with self.assertRaises(ValueError):emit(p,g,4,dict(cert,words=["0x1"]))

if __name__=="__main__":unittest.main()
