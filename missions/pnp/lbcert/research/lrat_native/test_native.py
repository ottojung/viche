"""Independent replay and static-emission regression; no Lean execution."""
import unittest
from pathlib import Path
import sys
import tempfile
from cert import pack,unpack,replay,read_proof,minimize_clause,solve
from encoding import enc2,rep_rows,g_mask
from emit import emit,CHECKER,PROMISE

sys.path.insert(0,str(Path(__file__).resolve().parents[5]))
from missions.pnp.validate import validate

class NativeTests(unittest.TestCase):
    def test_literal_replay(self):
        f=[[2],[3]]
        t=[2,0,0,2,1]
        self.assertTrue(replay(f,[1,2],t))
        self.assertFalse(replay(f,[1,2],[2,0,0,3,1]))
        self.assertFalse(replay(f,[1,1],t))
        self.assertFalse(replay(f,[1,2],[0,0,0,2,1]))
        self.assertFalse(replay(f,[1,2],t[:-1]))
    def test_pack(self):
        ts=list(range(2500))
        w,x=pack(ts)
        self.assertEqual(ts,unpack(w,x))
        with self.assertRaises(ValueError):unpack(w,[0])
    def test_trim(self):
        d={1:[2],2:[3,4],3:[6],4:[5]}
        self.assertEqual(minimize_clause([],list(d),d.__getitem__),((),[1,2,4]))
    def test_reject_rat(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'p';p.write_text('3 0 -1 2 0\n')
            with self.assertRaises(ValueError):read_proof(p,[[2],[3]])
    def test_native_static(self):
        solver=Path.home()/'.elan/toolchains/leanprover--lean4---v4.36.0/bin/cadical'
        if not solver.is_file():self.skipTest('pinned CaDiCaL unavailable')
        f=enc2(4,1,g_mask(2,2,6),rep_rows(2,2))
        self.assertEqual(len(f),121)
        r,status=solve(f,solver,5)
        self.assertEqual(status,'unsat')
        cert=dict(n=2,m=2,mask=6,bound=1,**r)
        meta={'id':'L-meta-999999','file':'lean/PEqualNP/Outside/L_meta_999999.lean','module':'PEqualNP.Outside.L_meta_999999','statement':'¬ (∃ C : PEqualNP.CircuitLowerBounds.Circuit, PEqualNP.MetaComplexity.FanInTwo C ∧ C.size ≤ 1 ∧ PEqualNP.Represents.Represents (fun u v : Fin 2 => (6 : ℕ).testBit (2 * u.val + v.val)) C)','imports':['PEqualNP.Defs',CHECKER,PROMISE]}
        data=emit(meta,cert)
        self.assertEqual(len(validate(meta,data)),64)
        with self.assertRaises(ValueError):emit(dict(meta,imports=['PEqualNP.Defs']),cert)
        with self.assertRaises(ValueError):emit(meta,dict(cert,mask=7))
        with self.assertRaises(ValueError):emit(meta,dict(cert,words=['0x'+'f'*524288]))
        with self.assertRaises(ValueError):emit(meta,dict(cert,words=['0x1']))
        r,status=solve([[2]],solver,5)
        self.assertEqual((r,status),(None,'sat'))

if __name__=='__main__':unittest.main()
