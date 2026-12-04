"""No live writes or Lean compilation; proof text and authorization tests."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp.lbcert.generators.readback_matrix import gen as g
from missions.pnp.lbcert import prelease as p

def statement(n,mask,k,pred="Monotone2"):
    return (f"∃ C : PEqualNP.CircuitLowerBounds.Circuit, PEqualNP.MetaComplexity.{pred} C ∧ "
            f"PEqualNP.MetaComplexity.NestedCover.ReadsBack {2*n} C ∧ C.size ≤ {k} ∧ "
            f"PEqualNP.Represents.Represents (fun (i : Fin {n}) (j : Fin {n}) => Nat.testBit {mask} ({n} * i.val + j.val)) C")

GID="L-meta-111"
MOD="PEqualNP.Outside.L_meta_111"
S=statement(6,1,1)
Q={"id":GID,"module":MOD,"file":"lean/PEqualNP/Outside/L_meta_111.lean","statement":S,"imports":["PEqualNP.Defs"]}
P,R=g.parse(S)
SOL=([("and",[0,6])],12)
RAW=g.emit(GID,S,P,R,SOL).encode()
CFG={"base":"a"*40,"authorization":"checker"}
FLAG={"base":CFG["base"],"checker_authorization":"checker","authorization":"readback-test","enabled":True}

class Tests(unittest.TestCase):
    def test_exact_shape(self):
        self.assertEqual(P,("matrix",6,6,1,1,"Monotone2"))
        for s in (S.replace("6 * i.val","6 * j.val"),S.replace("ReadsBack 12","ReadsBack 11"),
                  S.replace("6 * i.val","5 * i.val"),"¬ ("+S+")",S.replace("Fin 6) (j","Fin 5) (j"),
                  S.replace("Nat.testBit 1 ","Nat.testBit 68719476736 ")):
            self.assertIsNone(g.parse(s))
    def test_semantic_audit(self):
        self.assertTrue(g.valid(P,SOL))
        for sol in (([("and",[0,12])],12),([("and",[0,6])],13),
                    ([("or",[0,6])],12),([("not",[0])],12),([("and",[-1,6])],12)):
            self.assertFalse(g.valid(P,sol))
        self.assertEqual(g.lean_witness(P,RAW.decode()),SOL)
    def test_library_namespace(self):
        lib=g.emit("L-lib-111",S,P,R,SOL).encode()
        self.assertEqual(lib,RAW.replace(b"L_meta_111",b"L_lib_111"))
        self.assertEqual(g.lean_witness(P,lib.decode()),SOL)
    def test_canonical_scope(self):
        with self.assertRaises(ValueError):p.audited(Q,RAW)
        self.assertIn(b"#print axioms",p.audited(Q,RAW,scope=FLAG))
        for raw in (RAW+b"\n",RAW.replace(b".and",b".or"),RAW.replace(b"[0, 6]",b"[0, 12]")):
            with self.assertRaises(ValueError):p.audited(Q,raw,scope=FLAG)
    def test_permutation_and_transpose(self):
        s=statement(6,(1<<1)|(1<<2),2)
        q,_=g.parse(s)
        sol=([("or",[7,8]),("and",[0,12])],13)
        self.assertTrue(g.valid(q,sol))
        dest,_=g.parse(statement(6,(1<<8)|(1<<14),2))
        self.assertIsNotNone(g.lookup(dest,[{"problem":q,"solution":sol}]))
    def test_readback_opt_in(self):
        with patch.object(p,"private_json",side_effect=OSError):
            self.assertIsNone(p.readback_scope(CFG))
            with self.assertRaises(ValueError):p.family_scope(Q,CFG)
        with patch.object(p,"private_json",return_value={**FLAG,"base":"b"*40}):
            self.assertIsNone(p.readback_scope(CFG))
        with patch.object(p,"private_json",return_value=FLAG):
            self.assertEqual(p.family_scope(Q,CFG),FLAG)
            with patch.object(p,"enablement",return_value=CFG):
                self.assertTrue(p.compiler_authorized((CFG,120,FLAG)))
                with patch.object(p,"readback_scope",return_value=None):
                    self.assertFalse(p.compiler_authorized((CFG,120,FLAG)))
                    self.assertTrue(p.compiler_authorized((CFG,120)))
    def test_revoked_scope_cannot_create_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);private=root/"private";private.mkdir(mode=0o700)
            lean=private/"worktree"/"lean";lean.mkdir(parents=True)
            candidate=root/"candidate.lean";candidate.write_bytes(RAW)
            with patch.multiple(p,PRIVATE=private,PRODUCTION=root/"prod"), \
                    patch.object(p,"enablement",return_value=CFG), \
                    patch.object(p,"build_ready",return_value=True), \
                    patch.object(p,"metadata",return_value=Q), \
                    patch.object(p,"workspace",return_value=lean), \
                    patch.object(p,"readback_scope",side_effect=[FLAG,None]), \
                    patch.object(p,"managed",return_value=(0,"'"+MOD+"' does not depend on any axioms")):
                self.assertEqual(p.check(GID,candidate)["status"],"deferred")
                self.assertFalse((private/"receipts").exists())
                self.assertEqual(list(lean.iterdir()),[])
            with patch.multiple(p,PRIVATE=private,PRODUCTION=root/"prod"), \
                    patch.object(p,"enablement",return_value=CFG), \
                    patch.object(p,"build_ready",return_value=True), \
                    patch.object(p,"metadata",return_value=Q), \
                    patch.object(p,"workspace",return_value=lean), \
                    patch.object(p,"readback_scope",return_value=FLAG), \
                    patch.object(p,"managed",return_value=(0,"'"+MOD+"' does not depend on any axioms")):
                receipt=p.check(GID,candidate)
                self.assertEqual(receipt["status"],"ok")
                self.assertEqual(receipt["readback_scope"],FLAG)
                self.assertTrue(p.ready.exact_receipt(receipt,RAW))
                self.assertFalse((root/"prod").exists())

    def test_library(self):
        entries=g.library()
        self.assertTrue(entries)
        for e in entries:
            self.assertTrue(g.valid(tuple(e["problem"]),e["solution"]),e["gap"])

if __name__=="__main__":unittest.main()
