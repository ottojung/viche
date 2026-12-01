"""Offline value-lease contracts: no desk or GitHub writes."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp import allocator, assignment, brief, cli, config, desk, jobs, publish, state, support, value, validate, evidence, frontier

GID="L-meta-123"
TEMPLATE="(∀ n : Nat, n ≤ @@VALUE@@ → n ≤ @@VALUE@@)"
PACKET=dict(id=GID,kind="value",template=TEMPLATE,value_holes=2,value_max=10,
            file_form="lean/PEqualNP/Outside/V_meta_123__k<k>.lean",imports=["PEqualNP.Defs"])

class ValueTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root=self.tmp.name
        p=patch.multiple(config,STATE_ROOT=root,GAPS_DIR=root+"/gaps",CACHE_DIR=root+"/cache")
        p.start();self.addCleanup(p.stop)

    def acquire(self,lease="first",packet=PACKET):
        class Desk:
            def docs(self):return "fixture"
            def _next_gap(self,**kw):
                return {"gap":packet,"lease":{"id":lease,"expires_at":"2099-01-01T00:00:00Z","terms":{"kind":"value","level":"hard"}}}
        return cli.acquire(SimpleNamespace(hard=True,another=False,kind="value",level="hard",work_lane="research"),Desk(),False)

    @staticmethod
    def matrix_packet(t=14436261229,n=6,m=6):
        fn=f"PEqualNP.Represents.Represents (fun (i : Fin {n}) (j : Fin {m}) => Nat.testBit {t} ({m} * i.val + j.val)) C"
        prefix="PEqualNP.MetaComplexity.Monotone2 C"
        rb=f"PEqualNP.MetaComplexity.NestedCover.ReadsBack {n+m} C"
        template=f"(∃ C : PEqualNP.CircuitLowerBounds.Circuit, {prefix} ∧ {rb} ∧ C.size ≤ @@VALUE@@ ∧ {fn}) ∧ (∀ C : PEqualNP.CircuitLowerBounds.Circuit, {prefix} → {rb} → {fn} → @@VALUE@@ ≤ C.size)"
        return dict(PACKET,template=template,value_max=30)

    def test_matrix_floor_refuses_impossible_binding_without_mutation(self):
        p=self.matrix_packet()
        self.assertEqual(value.structural_floor(p),10)
        self.assertEqual(self.acquire(packet=p),0)
        before=state.load(GID)
        with self.assertRaisesRegex(ValueError,"necessary-input lower bound 10"):
            value.bind(GID,"first",1)
        self.assertEqual(state.load(GID),before)
        self.assertTrue(value.unbound(before))
        # A floor is not a claim that its value is exact.
        self.assertEqual(value.bind(GID,"first",19)["value"],19)

    def test_matrix_floor_exact_shape_only(self):
        p=self.matrix_packet()
        for t in (p["template"].replace("Monotone2","FanInTwo"),
                  p["template"].replace("ReadsBack 12","ReadsBack 11"),
                  p["template"].replace("14436261229","14436261230",1),
                  p["template"].replace("≤ C.size","≥ C.size"),
                  p["template"].replace("6 * i.val","5 * i.val")):
            self.assertIsNone(value.structural_floor(dict(p,template=t)))
        self.assertIsNone(value.structural_floor(PACKET))
        self.assertEqual(value.structural_floor(self.matrix_packet(0)),0)
        self.assertEqual(value.structural_floor(self.matrix_packet((1<<36)-1)),0)

    def test_matrix_floor_small_forward_enumeration(self):
        # Enumerate all monotone 2x2 truth-table circuits through four
        # gates. Include free missing output false and constant gates.
        import itertools
        base=frozenset((0,3,12,5,10))
        states={base}
        for k in range(5):
            for live in states:
                for t in live:
                    self.assertLessEqual(value.structural_floor(self.matrix_packet(t,2,2)),k)
            if k==4:break
            nxt=set(states)
            for live in states:
                for a,b in itertools.combinations_with_replacement(live,2):
                    for z in (a&b,a|b,0,15):
                        nxt.add(live|{z})
            states=nxt

    def test_unbound_then_exact_one_way_bind(self):
        self.assertEqual(self.acquire(),0)
        before=state.load(GID);self.assertTrue(value.unbound(before))
        self.assertIsNone(before["module"]);self.assertIsNone(before["path"])
        self.assertEqual(before["statement"],TEMPLATE)
        self.assertEqual(before["work_lane"],"research")
        self.assertIsNone(evidence.snapshot(before,Path(self.tmp.name),["lake","build","x"]))
        self.assertEqual(value.bind(GID,"first",4)["module"],"PEqualNP.Outside.V_meta_123__k4")
        after=state.load(GID)
        self.assertEqual(after["statement"],TEMPLATE.replace(value.TOKEN,"4"))
        self.assertEqual(after["value"],4)
        self.assertEqual(support.attempt(before),support.attempt(after))
        self.assertEqual(value.bind(GID,"first",4)["value"],4)
        with self.assertRaises(ValueError):value.bind(GID,"first",5)
        with self.assertRaises(ValueError):value.bind(GID,"stale",4)
        self.assertTrue(brief.matches(after,PACKET))
        self.assertFalse(brief.matches(after,dict(PACKET,value_max=11)))
        self.assertEqual(state.load(GID)["value_packet"],value.packet(PACKET))

    def test_fresh_lease_resets_binding_and_fences_old(self):
        self.acquire();value.bind(GID,"first",2)
        state.update(GID,state="RELEASED")
        self.assertEqual(self.acquire("second"),0)
        rec=state.load(GID)
        self.assertTrue(value.unbound(rec));self.assertIsNone(rec["module"])
        with self.assertRaises(ValueError):value.bind(GID,"first",2)
        self.assertEqual(value.bind(GID,"second",3)["value"],3)

    def test_guard_rejects_malformed_and_out_of_range(self):
        for key,x in [("value_holes",1),("value_holes",True),("value_max",10000),
                      ("file_form","/tmp/V_<k>.lean"),("imports",["Other.Module"]),
                      ("template","(@@VALUE@@ + 1 = @@VALUE@@); by trivial"),
                      ("template","(foo@@VALUE@@ = @@VALUE@@)"),
                      ("template","(foo @@VALUE@@ = @@VALUE@@) -- comment"),
                      ("template","(foo @@VALUE@@ = @@VALUE@@]")]:
            with self.subTest(key=key,x=x),self.assertRaises(ValueError):
                value.packet(dict(PACKET,**{key:x}))
        for k in (-1,11,True,1.0):
            with self.assertRaises(ValueError):value.concrete(PACKET,k)

    def test_submit_fails_unbound_and_exact_candidate_only(self):
        self.acquire()
        p=Path(self.tmp.name)/"candidate.lean"
        p.write_text("import PEqualNP.Defs\n\ntheorem PEqualNP.Outside.V_meta_123__k4 : "+TEMPLATE.replace(value.TOKEN,"4")+" := by\n  omega\n")
        with patch.object(jobs,"launch") as launch:
            with self.assertRaises(publish.StopPublish):jobs.submit(GID,p,expected_lease="first")
            self.assertFalse(launch.called)
            value.bind(GID,"first",4)
            self.assertEqual(jobs.submit(GID,p,expected_lease="first")["status"],"publishing")
            self.assertTrue(launch.called)
            self.assertEqual(state.load(GID)["candidate_digest"],hashlib.sha256(p.read_bytes()).hexdigest())

    def test_only_value_kind_advertises_value_capability(self):
        d=desk.Desk()
        with patch.object(d,"_call",return_value=(200,{"gap":None} )) as call,patch.object(desk,"retry_until",return_value=0):
            d._next_gap(hard=True,level="hard",kind="value")
            self.assertEqual(call.call_args.args[2]["value"],"1")
            d._next_gap(level="solid",kind="prove")
            self.assertNotIn("value",call.call_args.args[2])

    def test_research_literal_parser_and_template_guard(self):
        from missions.pnp import value_research
        t=18374403814970814088
        fn=f"PEqualNP.MetaComplexity.HasCircuitSize 6 (fun x : Fin 6 → Bool => ({t} : ℕ).testBit (PEqualNP.MetaComplexity.tableIndex x))"
        p=dict(PACKET,template=fn+" @@VALUE@@ ∧ ∀ t : ℕ, "+fn+" t → @@VALUE@@ ≤ t",value_max=15)
        self.assertEqual(value_research.table_of(p),t)
        with self.assertRaises(ValueError):value_research.table_of(PACKET)
        q=dict(p,template=p["template"].replace(str(t),str(t+1),1))
        with self.assertRaises(ValueError):value_research.table_of(q)

    def test_probe_respects_productive_batch_and_existing_value(self):
        now=time.time()
        snap={"complete":False,"observed":now,"ordinary":20,"offerable":20,
              "hard_value_offers":19,"gaps":{GID:{"kind":"value","level":"hard","held":0,"parallel":1,"points":121}}}
        d=SimpleNamespace(docs=lambda:"fixture",_next_gap=lambda **kw:None)
        with patch.object(d,"_next_gap",return_value=None) as call,patch.object(allocator.posting,"paused",return_value=False),patch.object(allocator.surge,"update",return_value=True):
            allocator.fill(d,{},now,snap)
            self.assertTrue(all(c.kwargs.get("kind")!="value" for c in call.call_args_list))
        self.acquire()
        with patch.object(d,"_next_gap",return_value=None) as call,patch.object(allocator.posting,"paused",return_value=False),patch.object(allocator.surge,"update",return_value=False):
            allocator.fill(d,{},now,snap)
            self.assertEqual(sum(c.kwargs.get("kind")=="value" for c in call.call_args_list),1)
        state.update(GID,work_lane="posting")
        with patch.object(d,"_next_gap",return_value=None) as call,patch.object(allocator.posting,"paused",return_value=False),patch.object(allocator.surge,"update",return_value=False):
            allocator.fill(d,{},now,snap)
            self.assertTrue(all(c.kwargs.get("kind")!="value" for c in call.call_args_list))

    def test_actual_offer_intersection(self):
        snap={"complete":True,"gaps":{GID:{"kind":"value","level":"hard"}}}
        self.assertEqual(frontier.value_offers(snap,[dict(PACKET,offerable_now=True,pr_open=0)]),1)
        self.assertEqual(frontier.value_offers(snap,[dict(PACKET,offerable_now=False,pr_open=0)]),0)
        self.assertEqual(frontier.value_offers(snap,[dict(PACKET,offerable_now=True,pr_open=1)]),0)
        self.assertEqual(frontier.value_offers(snap,[dict(PACKET,offerable_now=True)]),0)
        self.assertIsNone(frontier.value_offers(dict(snap,complete=False),[]))
        partial=dict(snap,complete=False)
        self.assertEqual(frontier.value_offers(partial,[dict(PACKET,offerable_now=True,pr_open=0)]),1)
        self.assertIsNone(frontier.value_offers(dict(partial,gaps={}),[dict(PACKET,offerable_now=True,pr_open=0)]))
        self.assertIsNone(frontier.positive_value_count(dict(partial,observed=0,hard_value_offers=1),100))
        self.assertEqual(frontier.positive_value_count(dict(partial,observed=99,hard_value_offers=1),100),1)

    def test_partial_aggregate_value_probe_evidence(self):
        now=100
        snap={"complete":False,"observed":99,"offerable":2346,"nonvalue":391,"gaps":{}}
        self.assertEqual(frontier.positive_value_count(snap,now),1955)
        self.assertEqual(frontier.positive_value_count(dict(snap,hard_value_offers=4),now),1955)
        for edits in ({"observed":39},{"observed":101},{"nonvalue":None},
                      {"nonvalue":2346},{"nonvalue":2347},{"offerable":True},
                      {"nonvalue":-1},{"offerable":None}):
            self.assertIsNone(frontier.positive_value_count(dict(snap,**edits),now))

    def test_quiet_backoff_value_probe_one_bounded_research_lease(self):
        class Desk:
            calls=[]
            def docs(self):return "fixture"
            def _next_gap(self,**kw):
                self.calls.append(kw)
                if kw.get("kind")=="value":
                    return {"gap":PACKET,"lease":{"id":"first","expires_at":"2099-01-01T00:00:00Z","terms":{"kind":"value","level":"hard"}}}
                return None
        now=time.time();d=Desk();mem={"posting_retry_at":now+60}
        snap={"complete":False,"observed":now,"ordinary":20,"offerable":20,
              "nonvalue":1,"gaps":{}}
        with patch.object(allocator.posting,"launch") as launch, patch.object(allocator.posting,"paused",return_value=False),patch.object(allocator.surge,"update",return_value=False):
            self.assertIn(GID,allocator.fill(d,mem,now,snap))
            self.assertEqual(d.calls[0]["kind"],"value")
            self.assertEqual(state.load(GID)["work_lane"],"research")
            allocator.fill(d,mem,now+2,snap)
            self.assertEqual(sum(c.get("kind")=="value" for c in d.calls),1)
            launch.assert_not_called()

if __name__=="__main__":unittest.main()
