"""Offline desk recommendation and level fallback contract."""
import json
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp import allocator,cli,config,desk,desk_hint,state

GID="L-meta-1991"
NOTE=("No open step is free right now. The nearest free one is "+GID+
      ", a hard refute step worth 135 points: ask with &level=hard&kind=refute, or without filters.")
NOW=10000

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        root=self.tmp.name
        p=patch.multiple(config,STATE_ROOT=root,GAPS_DIR=root+"/gaps",CACHE_DIR=root+"/cache")
        p.start();self.addCleanup(p.stop)
        self.snap=dict(complete=True,observed=NOW,offerable=10,ordinary=10,
                       gaps={GID:dict(level="hard",kind="refute",held=0,parallel=2,points=135)})
    def record(self):
        desk_hint.record(dict(note=NOTE,retry_after_s=300),NOW-300,"open",None)
    def test_exact_parser_and_bad_inputs(self):
        q=desk_hint.parse(NOTE,300,NOW,"open",None)
        self.assertEqual((q["gap"],q["level"],q["kind"],q["not_before"],q["until"]),
                         (GID,"hard","refute",NOW+300,NOW+420))
        for note in (NOTE.replace("&kind=refute","&kind=prove"),NOTE+" extra",
                     NOTE.replace(GID,"../../etc/passwd"),"rate limit",None):
            self.assertIsNone(desk_hint.parse(note,300,NOW))
        for retry in (0,-1,901,float("inf"),float("nan"),True,"300"):
            self.assertIsNone(desk_hint.parse(NOTE,retry,NOW))
        self.assertIsNone(desk_hint.parse(NOTE,300,NOW,"hard","refute"))
        self.assertEqual(desk_hint.parse(NOTE.replace("refute","value"),300,NOW)["kind"],"value")
        self.assertIsNone(desk_hint.parse(NOTE.replace("refute","value").replace("hard","solid"),300,NOW))
    def test_value_lane_closed_at_cap(self):
        held=[{"value_packet":{"x":1},"work_lane":"research"},{"value_packet":{"x":1},"work_lane":"research"}]
        self.assertTrue(desk_hint.value_lane_open(held[:1],50))
        self.assertFalse(desk_hint.value_lane_open(held,50))
    def test_once_after_retry_and_current_status(self):
        self.record()
        mem={}
        self.assertIsNone(desk_hint.choose(mem,dict(self.snap,observed=NOW-1),NOW-1,[],False))
        q=desk_hint.choose(mem,self.snap,NOW,[],False)
        self.assertEqual(q["kind"],"refute")
        desk_hint.consume(mem,q,NOW)
        self.assertIsNone(desk_hint.choose(mem,self.snap,NOW,[],False))
        self.record()
        self.assertIsNotNone(desk_hint.choose({},dict(self.snap,complete=False),NOW,[],False))
        for snap in (dict(self.snap,observed=NOW-61),
                     dict(self.snap,gaps={}),dict(self.snap,offerable=0),
                     dict(self.snap,offerable_levels={"warmup":10}),
                     dict(self.snap,gaps={GID:dict(level="hard",kind="refute",held=1,parallel=1)})):
            self.assertIsNone(desk_hint.choose({},snap,NOW,[],False))
        self.assertIsNone(desk_hint.choose({},self.snap,NOW,[],True))
        self.assertIsNone(desk_hint.choose({},dict(self.snap,observed=NOW+121),NOW+121,[],False))
    def test_value_hint_requires_spare_value_lane(self):
        note=NOTE.replace("refute","value")
        desk_hint.record(dict(note=note,retry_after_s=300),NOW-300,"open",None)
        snap=dict(self.snap,complete=False,gaps={GID:dict(level="hard",kind="value",held=0,parallel=1)})
        q=desk_hint.choose({},snap,NOW,[],False)
        self.assertEqual(q["kind"],"value")
        self.assertIsNone(desk_hint.choose({},snap,NOW,[{"gap_id":"L-meta-5","value_packet":{"id":"L-meta-5"}}],False))
        # Desk-directed hint bypasses speculative probe cooldown; server
        # retry_after_s is already honored by not_before.
        q2=desk_hint.choose({"last_value_probe":NOW-1},snap,NOW,[],False)
        self.assertEqual(q2["kind"],"value")
        mem={}
        desk_hint.consume(mem,q2,NOW)
        self.assertEqual(mem["last_value_probe"],NOW)

    def test_value_hint_partial_aggregate_and_live_research(self):
        note=NOTE.replace("refute","value")
        desk_hint.record(dict(note=note,retry_after_s=300),NOW-300,"open",None)
        snap=dict(self.snap,complete=False,gaps={},offerable=100,nonvalue=20)
        held=[{"gap_id":"L-meta-5","work_lane":"research","value_packet":{"id":"L-meta-5"}}]
        self.assertIsNotNone(desk_hint.choose({},snap,NOW,held,False))
        self.assertIsNone(desk_hint.choose({},dict(snap,complete=True),NOW,held,False))
        self.assertIsNone(desk_hint.choose({},dict(snap,nonvalue=100),NOW,held,False))
        self.assertIsNone(desk_hint.choose({},dict(snap,gaps={GID:dict(level="hard",kind="value",held=1,parallel=1)}),NOW,held,False))
        self.assertIsNone(desk_hint.choose({},snap,NOW,[dict(held[0],work_lane="posting")],False))
        # Desk-directed hint bypasses speculative probe cooldown.
        self.assertIsNotNone(desk_hint.choose({"last_value_probe":NOW-1},snap,NOW,held,False))

    def test_follows_hint_once_without_override_or_proof_of(self):
        self.record()
        calls=[]
        class D:
            def docs(self):return "fixture"
            def _next_gap(self,**kw):
                calls.append(kw)
                if len(calls)>1:return None
                return {"gap":{"id":GID,"statement":"True","module":"PEqualNP.Outside.L_meta_1991",
                               "file":"lean/PEqualNP/Outside/L_meta_1991.lean"},
                        "lease":{"id":"fixture","expires_at":"2099-01-01T00:00:00Z",
                                 "terms":{"level":"hard","kind":"refute"}}}
        mem={}
        with patch.object(allocator.posting,"launch") as launch,patch.object(allocator.posting,"paused",return_value=False),patch.object(allocator.surge,"update",return_value=False):
            self.assertEqual(allocator.fill(D(),mem,NOW,self.snap),[GID])
            self.assertEqual(calls[0]["kind"],"refute");self.assertEqual(calls[0]["level"],"hard")
            self.assertNotIn("proof_of",calls[0])
            self.assertEqual(state.load(GID)["work_lane"],"research")
            self.assertEqual(sum(x.get("level")=="hard" for x in calls),1)
            launch.assert_not_called()
    def test_global_cooldown_not_bypassed(self):
        self.record()
        d=SimpleNamespace(_next_gap=lambda **kw: self.fail("mutating request during cooldown"))
        with patch.object(desk,"retry_until",return_value=time.time()+10),patch.object(allocator.posting,"paused",return_value=False),patch.object(allocator.surge,"update",return_value=False):
            self.assertEqual(allocator.fill(d,{},NOW,self.snap),[])
    def test_exact_warmup_or_hard_fallback_no_false_solid(self):
        for level in ("warmup","hard"):
            calls=[]
            class D:
                def docs(self):return "fixture"
                def _next_gap(self,**kw):
                    calls.append(kw);return None
            with patch.object(allocator.posting,"paused",return_value=False),patch.object(allocator.surge,"update",return_value=False):
                allocator.fill(D(),{},NOW,dict(self.snap,offerable_levels={level:10}))
            self.assertEqual([c["level"] for c in calls],[level])
    def test_no_gaps_or_rate_limit_clears_prior_hint(self):
        self.record()
        desk_hint.record(dict(note="Too many requests",retry_after_s=300),NOW,"solid",None)
        self.assertIsNone(desk_hint.choose({},self.snap,NOW,[],False))

if __name__=="__main__":unittest.main()
