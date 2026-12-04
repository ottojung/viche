"""Offline fast value route: use real emitter, mock all publication/desk I/O."""
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp import cli,config,posting,state,support,value,value_fast,validate,fastlane
from missions.pnp.lbcert import ready

GID="L-meta-123"
def packet(t):
    f=f"PEqualNP.MetaComplexity.HasCircuitSize 7 (fun x : Fin 7 → Bool => ({t} : ℕ).testBit (PEqualNP.MetaComplexity.tableIndex x))"
    return dict(id=GID,kind="value",template=f+" @@VALUE@@ ∧ ∀ t : ℕ, "+f+" t → @@VALUE@@ ≤ t",
                value_holes=2,value_max=20,file_form="lean/PEqualNP/Outside/V_meta_123__k<k>.lean",imports=["PEqualNP.Defs"])

class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        p=patch.multiple(config,STATE_ROOT=tmp.name,GAPS_DIR=tmp.name+"/gaps",CACHE_DIR=tmp.name+"/cache")
        p.start();self.addCleanup(p.stop)
        q=patch.object(posting,"older_rival",return_value=False)
        q.start();self.addCleanup(q.stop)
    def acquire(self,p,lease="first"):
        class Desk:
            def docs(self):return "fixture"
            def _next_gap(self,**kw):return {"gap":p,"lease":{"id":lease,"expires_at":"2099-01-01T00:00:00Z","terms":{"kind":"value","level":"hard"}}}
        self.assertEqual(cli.acquire(SimpleNamespace(hard=True,another=False,kind="value",level="hard",work_lane="research"),Desk(),False),0)
        return state.load(GID)
    def test_exact_value_routed_and_submitted(self):
        r=self.acquire(packet(1<<127))
        self.assertEqual(r["work_lane"],"posting")
        self.assertTrue(value.unbound(r))
        def submit(gid,path,expected_lease):
            current=state.load(gid)
            self.assertEqual(expected_lease,"first")
            self.assertEqual(current["value"],6)
            self.assertEqual(current["module"],"PEqualNP.Outside.V_meta_123__k6")
            meta=dict(id=gid,file=current["path"],module=current["module"],
                      statement=current["statement"],imports=current["imports"])
            digest=validate.validate(meta,Path(path).read_bytes())
            state.update(gid,queued_lease=expected_lease,candidate_digest=digest)
            return {"status":"publishing"}
        with patch.object(posting.jobs,"submit",side_effect=submit) as send,patch.object(ready,"competition",return_value={}):
            posting.run(GID,support.attempt(r))
        send.assert_called_once()
        self.assertEqual(state.load(GID)["posting"]["result"],"submitted")
    def test_unknown_returns_to_research_without_binding_or_release(self):
        r=self.acquire(packet(1<<127))
        with patch.object(value_fast,"generate",return_value=("unknown",None,None)),patch.object(posting.jobs,"submit") as send,patch.object(ready,"competition",return_value={}):
            posting.run(GID,support.attempt(r))
        send.assert_not_called();self.assertTrue(value.unbound(state.load(GID)))
        with patch.object(fastlane,"release") as release,patch.object(posting,"launch") as launch:
            for _ in range(2):
                posting.maintain(None,{},time.time()+3000,{},[state.load(GID)])
            release.assert_not_called();launch.assert_not_called()
        self.assertEqual(state.load(GID)["work_lane"],"research")
    def test_stale_or_changed_lane_does_not_bind(self):
        r=self.acquire(packet(1<<127))
        def lost(rec,work):
            path=work/"candidate.lean";path.write_text("fixture")
            posting.set_lane(rec,"research")
            return "generated",path,6
        with patch.object(value_fast,"generate",side_effect=lost),patch.object(posting.jobs,"submit") as send,patch.object(ready,"competition",return_value={}):
            posting.run(GID,support.attempt(r))
        send.assert_not_called();self.assertTrue(value.unbound(state.load(GID)))
        with self.assertRaises(ValueError):value.bind(GID,"first",6,expected_lane="posting")
    def test_unsupported_template_preserves_normal_research(self):
        p=dict(packet(1<<127),template="(∀ n : Nat, n ≤ @@VALUE@@ → n ≤ @@VALUE@@)")
        self.assertEqual(self.acquire(p)["work_lane"],"research")
        self.assertFalse(value_fast.supports(p))
        self.assertFalse(value_fast.supports(packet(0)))
    def test_no_submit_for_competing_pr(self):
        r=self.acquire(packet(1<<127))
        with patch.object(ready,"competition",return_value={GID:1}),patch.object(value_fast,"generate") as gen:
            posting.run(GID,support.attempt(r))
        gen.assert_not_called();self.assertTrue(value.unbound(state.load(GID)))

if __name__=="__main__":unittest.main()
