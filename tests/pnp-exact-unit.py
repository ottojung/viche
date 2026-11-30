"""Offline checks for ordinary exact-unit selection and static candidate stock."""
from pathlib import Path
import datetime
import json
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp import allocator,cli,config,desk,exact_target,posting,state,support,value,value_fast
from missions.pnp.lbcert import ready

GID="L-meta-123"
def packet():
    f=f"PEqualNP.MetaComplexity.HasCircuitSize 7 (fun x : Fin 7 → Bool => ({1<<127} : ℕ).testBit (PEqualNP.MetaComplexity.tableIndex x))"
    return dict(id=GID,kind="value",template=f+" @@VALUE@@ ∧ ∀ t : ℕ, "+f+" t → @@VALUE@@ ≤ t",
                value_holes=2,value_max=20,file_form="lean/PEqualNP/Outside/V_meta_123__k<k>.lean",imports=["PEqualNP.Defs"],
                offerable_now=True,held_now=False,pr_open=0)

class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        p=patch.multiple(config,STATE_ROOT=tmp.name,GAPS_DIR=tmp.name+"/gaps",CACHE_DIR=tmp.name+"/cache")
        p.start();self.addCleanup(p.stop)
        self.now=int(time.time())
        self.snap=dict(observed=self.now,complete=False,gaps={})
        self.packet=packet()
        path=Path(tmp.name)/"lbcert"/"gaps-cache.json";path.parent.mkdir()
        path.write_text(json.dumps(dict(gaps=[self.packet],desk_read_at=datetime.datetime.fromtimestamp(self.now,datetime.timezone.utc).isoformat())))
        Path(str(path)+".meta").write_text(json.dumps(dict(at=self.now)))
    def test_wire_exact_not_proof_of(self):
        d=desk.Desk()
        with patch.object(d,"_call",return_value=(200,dict(gap=self.packet,lease="l"))) as call:
            self.assertEqual(d._next_gap(unit=GID,value_capable=True)["gap"]["id"],GID)
        params=call.call_args.args[2]
        self.assertEqual(params["gap"],GID);self.assertEqual(params["value"],"1")
        self.assertNotIn("have",params);self.assertNotIn("kind",params)
        with self.assertRaises(desk.DeskError):d._next_gap(unit=GID,proof_of=GID)
        with patch.object(d,"_call",return_value=(200,dict(gap=dict(self.packet,id="L-meta-124"),lease="l"))):
            with self.assertRaises(desk.DeskError):d._next_gap(unit=GID)
    def test_direct_zero_and_partial_status(self):
        mem={}
        with patch.object(exact_target.freshness,"recent",return_value={GID:self.now}),patch.object(exact_target.competition,"observe",return_value={GID:0}) as query:
            target=exact_target.choose(self.snap,mem,self.now)
        self.assertEqual(target["gid"],GID);query.assert_called_once_with([GID],diagnostic={})
        self.assertTrue(exact_target.recheck(target,self.snap,self.now))
        self.assertFalse(exact_target.recheck(target,self.snap,self.now+31))
        self.assertFalse(exact_target.recheck(target,dict(self.snap,complete=True),self.now))
        self.assertFalse(exact_target.recheck(target,dict(self.snap,gaps={GID:dict(held=1,parallel=1)}),self.now))
    def test_no_unknown_or_contested(self):
        for counts in ({},{GID:1},{GID:False}):
            mem={}
            with patch.object(exact_target.freshness,"recent",return_value={GID:self.now}),patch.object(exact_target.competition,"observe",return_value=counts):
                self.assertIsNone(exact_target.choose(self.snap,mem,self.now))
            self.assertEqual(mem["exact_unit_probed"][GID],self.now)
    def test_allocator_acquires_exact_unit_and_launches(self):
        class Desk:
            def docs(self):return "fixture"
            def _next_gap(self,**kw):
                assert kw["unit"]==GID and kw["value_capable"] is True and "proof_of" not in kw
                return dict(gap=packet(),lease=dict(id="l",expires_at="2099-01-01T00:00:00Z",terms=dict(kind="value",level="hard")))
        with patch.object(exact_target.freshness,"recent",return_value={GID:self.now}),patch.object(exact_target.competition,"observe",return_value={GID:0}),patch.object(desk,"lease_limit",return_value=1),patch.object(allocator.posting,"launch",return_value=True) as launch:
            self.assertEqual(allocator.fill(Desk(),{},self.now,self.snap),[GID])
        self.assertTrue(value.unbound(state.load(GID)))
        launch.assert_called_once_with(GID)

    def test_stock_reproduces_and_routes_without_receipt(self):
        work=Path(config.STATE_ROOT)
        result,path,k=value_fast.generate(dict(value_packet=self.packet,gap_id=GID),work)
        self.assertEqual((result,k),("generated",6))
        raw=path.read_bytes()
        with patch.object(exact_target.subprocess,"run"):
            exact_target.stage(self.packet,raw,"fixture","a"*40)
        self.assertEqual(exact_target.value_source(self.packet),(6,raw))
        self.assertIsNone(ready.verified(GID))
        self.assertIsNone(exact_target.value_source(dict(self.packet,value_max=19)))
        class Desk:
            def docs(self):return "fixture"
            def _next_gap(self,**kw):
                assert kw["unit"]==GID and kw["value_capable"] is True and "proof_of" not in kw
                return dict(gap=packet(),lease=dict(id="l",expires_at="2099-01-01T00:00:00Z",terms=dict(kind="value",level="hard")))
        self.assertEqual(cli.acquire(SimpleNamespace(hard=False,another=False,unit=GID,value_capable=True,work_lane="posting"),Desk(),False),0)
        r=state.load(GID);self.assertEqual(r["work_lane"],"posting")
        self.assertTrue(value.unbound(r))
        def submit(gid,path,expected_lease):
            current=state.load(gid)
            self.assertEqual(current["value"],6);self.assertEqual(Path(path).read_bytes(),raw)
            state.update(gid,queued_lease=expected_lease,candidate_digest="fixture")
            return {"status":"publishing"}
        with patch.object(posting,"older_rival",return_value=False),patch.object(ready,"competition",return_value={}),patch.object(posting.jobs,"submit",side_effect=submit) as send:
            posting.run(GID,support.attempt(r))
        send.assert_called_once()
        self.assertEqual(state.load(GID)["posting"]["result"],"submitted")
        (exact_target.directory()/(GID+".lean")).write_bytes(raw+b"\n")
        self.assertIsNone(exact_target.value_source(self.packet))

if __name__=="__main__":unittest.main()
