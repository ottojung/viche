#!/usr/bin/env python3
"""Offline lease allocation policy, no external mutations."""
import os
import fcntl
import json
import time
from types import SimpleNamespace
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from missions.pnp import allocator, assignment, cli, config, desk, focus, portfolio, staff, state, support

NOW = 10000


class Desk:
    def __init__(self, offers=()):
        self.offers = list(offers)
        self.calls = []
        self.kinds = []
        self.releases = []

    def docs(self):
        return "fixture"

    def _next_gap(self, hard=False, another=False, level=None, kind=None):
        self.kinds.append(kind)
        self.calls.append((hard, another, level))
        if not self.offers:
            return None
        expected, result = self.offers.pop(0)
        assert expected == hard, (expected, hard)
        if result is None:
            return None
        return {"gap":{"id":result, "statement":"True", "module":"PEqualNP.Outside."+result.replace("-","_"),
                       "file":"lean/PEqualNP/Outside/"+result.replace("-","_")+".lean"},
                "lease":"lease-"+result}

    def release(self, lease, reason):
        self.releases.append((lease,reason))
        return {}


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = self.tmp.name
        self.patch = patch.multiple(config, STATE_ROOT=root, GAPS_DIR=root+"/gaps", CACHE_DIR=root+"/cache")
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.addCleanup(self.tmp.cleanup)
        mirror = patch.object(staff.gitctl, "ensure_mirror", return_value="a" * 40)
        mirror.start()
        self.addCleanup(mirror.stop)
        launch=patch.object(allocator.posting,"launch",return_value=True)
        self.launch=launch.start()
        self.addCleanup(launch.stop)

    def add(self, gap="L-meta-1", **extra):
        fields = dict(state="LEASED", lease="lease-"+gap, lease_obtained_at=NOW-1800,
                      lease_expires_at=NOW+1200, statement="True")
        fields.update(extra)
        return state.create(gap, **fields)

    def test_observation_cache_is_read_only_and_expires(self):
        with patch.object(allocator.frontier,"refresh") as refresh,patch.object(allocator,"bound_roster",return_value=({("L-meta-1","lease-1")},{"L-meta-2"})):
            self.assertTrue(allocator.observe()["complete"])
        refresh.assert_called_once()
        self.assertEqual(allocator.observed_roster(),({("L-meta-1","lease-1")},{"L-meta-2"}))
        self.assertIsNone(allocator.observed_roster(time.time()+60))
        with patch.object(allocator.frontier,"refresh"),patch.object(allocator,"bound_roster",return_value=None):
            self.assertFalse(allocator.observe()["complete"])
        self.assertIsNone(allocator.observed_roster())

    def test_retired_next_reports_retirement_not_a_shape_error(self):
        # HTTP 410 is a retired interface, not a malformed payload.  The
        # allocator log said "unexpected desk next shape" for about a day while
        # the real cause was the v1 retirement, hiding the diagnosis.
        d = desk.Desk(request=lambda method, url, params=None: (410, "gone"),
                      min_interval=0, sleep=lambda seconds: None)
        with self.assertRaises(desk.DeskError) as caught:
            d._next_gap()
        self.assertIn("retired", str(caught.exception))
        self.assertNotIn("shape", str(caught.exception))

    def test_cached_tick_does_not_fetch_slow_observations(self):
        with patch.object(allocator,"bound_roster",side_effect=AssertionError("network roster")),patch.object(allocator.frontier,"refresh",side_effect=AssertionError("network frontier")):
            self.assertEqual(allocator.tick(Desk(),now=NOW,cached=True)["held"],0)

    def test_explicit_issuance_pause_is_fresh_and_does_not_override_unknown(self):
        raw={"issuing":"paused","open_gaps":1000,"offerable_now":500,
             "offerable_now_without_value":400,"gaps":[]}
        snap=allocator.frontier.normalize(raw,NOW)
        self.assertFalse(snap["complete"])
        self.assertTrue(allocator.frontier.issuing_paused(snap,NOW+60))
        self.assertFalse(allocator.frontier.issuing_paused(snap,NOW+61))
        self.assertFalse(allocator.frontier.issuing_paused(snap,NOW-1))
        self.assertFalse(allocator.frontier.issuing_paused(dict(snap,issuing="open"),NOW))
        self.assertFalse(allocator.frontier.issuing_paused(dict(snap,issuing=None),NOW))
        d=Desk()
        with patch.object(allocator.freshness,"recent",side_effect=AssertionError("unneeded probe")):
            self.assertEqual(allocator.fill(d,{},NOW,snap),[])
        self.assertEqual(d.calls,[])
        self.assertEqual(d.releases,[])

    def test_explicit_pause_does_not_preempt_or_block_already_held_submission(self):
        from missions.pnp.lbcert import ready
        gid="L-meta-99"
        snap={"issuing":"paused","observed":NOW,"gaps":{}}
        d=Desk()
        with patch.object(ready,"verified",return_value={"checked_at":NOW}), \
             patch.object(allocator.freshness,"fresh",return_value=True), \
             patch.object(allocator.freshness,"recent",return_value={gid:NOW}), \
             patch.object(allocator.frontier,"load",return_value=snap), \
             patch.object(allocator.fastlane,"submit_ready") as submit:
            self.assertEqual(allocator.proof_of_now(gid,d,NOW),"desk issuing paused")
            self.add(gid,work_lane="posting")
            self.assertEqual(allocator.proof_of_now(gid,d,NOW),"already held")
            submit.assert_called_once_with(gid)
        self.assertEqual(d.calls,[])
        self.assertEqual(d.releases,[])

    def test_fresh_solid_fill_and_cap(self):
        d=Desk([(False,"L-meta-"+str(i)) for i in range(1,6)])
        mem={}
        self.assertEqual(len(allocator.fill(d,mem,NOW,{"ordinary":1,"offerable":3})),5)
        self.assertEqual(len(cli.held_records()),5)
        self.assertEqual(d.calls,[(False,False,"solid")]+[(False,True,"solid")]*4)
        self.assertEqual(self.launch.call_count,5)
        self.assertTrue(all(r["work_lane"]=="posting" for r in cli.held_records()))
        self.assertEqual(allocator.fill(d,mem,NOW+30,{}),[])
        self.assertEqual(len(d.calls),5)

    def test_kind_bias_uses_three_of_four_requests_and_only_fresh_evidence(self):
        from missions.pnp import posting_kind
        observed={"schema":2,"at":NOW,"prove":736,"refute":1173,"prove_match":429,"refute_match":0}
        state.atomic_write(posting_kind.path(),json.dumps(observed))
        snap={"complete":True,"observed":NOW,"ordinary":100,"offerable":100}
        d=Desk([(False,"L-meta-"+str(i)) for i in range(1,6)])
        self.assertEqual(len(allocator.fill(d,{},NOW,snap)),5)
        # 58% matched vs 0%: exploration drops to one request in sixteen.
        self.assertEqual(d.kinds,["prove"]*5)
        self.assertIsNone(posting_kind.choose({},dict(snap,observed=NOW+200),NOW+200))
        self.assertIsNone(posting_kind.choose({},dict(snap,complete=False),NOW))
        state.atomic_write(posting_kind.path(),json.dumps(dict(observed,refute_match=1200)))
        self.assertIsNone(posting_kind.choose({},snap,NOW))

    def test_kind_summary_is_advisory_and_excludes_contested_or_unavailable(self):
        from missions.pnp import posting_kind
        snapshot={"gaps":{str(i):{"level":"solid","kind":"refute" if i==2 else "prove"} for i in range(1,7)}}
        snapshot["gaps"]["6"]["level"]="open"
        def row(i, statement, **kw):
            return dict({"id":str(i),"statement":statement,"offerable_now":True},**kw)
        rows=[row(1,"True"),row(2,"¬ False"),row(3,"True",pr_open=True),
              row(4,"True",offerable_now=False),row(5,"unknown"),row(6,"True"),row(1,"True")]
        self.assertEqual(posting_kind.summarize(snapshot,rows,lambda x:x=="True"),
                         {"prove":2,"refute":1,"prove_match":1,"refute_match":0})

    def test_kind_bias_uses_actual_kind_and_sparse_advantage(self):
        from missions.pnp import posting_kind
        snap={"complete":True,"observed":NOW}
        observed={"schema":2,"at":NOW,"prove":415,"refute":168,
                  "prove_match":66,"refute_match":0}
        state.atomic_write(posting_kind.path(),json.dumps(observed))
        mem={}
        self.assertEqual([posting_kind.choose(mem,snap,NOW) for _ in range(4)],
                         ["prove","prove","prove",None])
        extreme=dict(observed,prove=100,prove_match=60)
        state.atomic_write(posting_kind.path(),json.dumps(extreme))
        mem2={}
        self.assertEqual([posting_kind.choose(mem2,snap,NOW) for _ in range(16)],
                         ["prove"]*15+[None])
        state.atomic_write(posting_kind.path(),json.dumps(dict(
            observed,prove_match=0,refute_match=24)))
        self.assertEqual([posting_kind.choose(mem,snap,NOW) for _ in range(4)],
                         ["refute","refute","refute",None])
        state.atomic_write(posting_kind.path(),json.dumps(dict(observed,schema=1)))
        self.assertIsNone(posting_kind.choose(mem,snap,NOW))
        rows=[{"id":"L-meta-1","statement":"¬ False","offerable_now":True}]
        raw={"gaps":[{"id":"L-meta-1","level":"solid","kind":"prove"}],"open_gaps":1}
        normalized=allocator.frontier.normalize(raw,NOW)
        self.assertEqual(posting_kind.summarize(normalized,rows,lambda _:True),
                         {"prove":1,"refute":0,"prove_match":1,"refute_match":0})

    def test_single_open_research_lease_when_high_value_available(self):
        d=Desk([(False,"L-meta-"+str(i)) for i in range(2,6)]+[(True,"L-meta-1")])
        snap={"gaps":{"L-meta-1":{"points":900,"level":"open","held":0,"parallel":1}}}
        self.assertEqual(len(allocator.fill(d,{},NOW,snap)),5)
        self.assertEqual(d.calls[-1],(True,True,"open"))
        self.assertEqual(d.calls[:-1],[(False,False,"solid")]+[(False,True,"solid")]*3)
        self.assertEqual(state.load("L-meta-1")["work_lane"],"research")
        self.assertEqual(self.launch.call_count,4)

    def test_open_probe_uses_spare_slot_despite_live_research_and_reservation(self):
        # Live 2026-11-28 defect: a high-value open unit was advertised while
        # a research lease was live and a fresh observation reserved the last
        # slot. The old `not research` guard plus the reservation break left
        # that slot idle. A due bounded probe fills it without preemption.
        for gid, lane in (("L-meta-1", "research"), ("L-meta-2", "posting"),
                          ("L-meta-3", "posting"), ("L-meta-4", "posting")):
            self.add(gid, work_lane=lane)
        snap = {"complete": True, "observed": NOW, "ordinary": 12, "offerable": 12,
                "gaps": {"L-meta-1": {"points": 900, "level": "open", "held": 1, "parallel": 1},
                         "L-meta-9": {"points": 1000, "level": "open", "held": 0, "parallel": 1},
                         "L-meta-8": {"points": 10, "level": "solid", "held": 0, "parallel": 1}}}
        d = Desk([(True, "L-meta-9")]); mem = {}
        with patch.object(allocator.freshness, "recent", return_value={"L-meta-8": NOW-2}):
            self.assertEqual(allocator.fill(d, mem, NOW, snap), ["L-meta-9"])
            self.assertEqual(allocator.fill(d, mem, NOW+5, snap), [])
        self.assertEqual(d.calls, [(True, True, "open")])
        self.assertEqual(state.load("L-meta-9")["work_lane"], "research")
        self.launch.assert_not_called()

    def test_value_wave_uses_spare_capacity_before_random_posting(self):
        self.add("L-meta-1",work_lane="research")
        d=Desk([(True,"L-meta-9")])
        mem={}
        snap={"complete":False,"observed":NOW,"offerable":30,
              "ordinary":30,"nonvalue":20,"hard_value_offers":10,"gaps":{}}
        with patch.object(allocator.surge,"update",return_value=False):
            self.assertIn("L-meta-9",allocator.fill(d,mem,NOW,snap))
            self.assertEqual(d.kinds[0],"value")
            self.assertEqual(mem["last_value_probe"],NOW)
            self.assertEqual(d.calls[0],(True,True,"hard"))
            d2=Desk()
            allocator.fill(d2,{},NOW,dict(snap,observed=NOW-61))
            self.assertNotIn("value",d2.kinds)
            d3=Desk()
            allocator.fill(d3,mem,NOW+1,snap)
            self.assertNotIn("value",d3.kinds)

    def test_value_wave_preserves_held_value_and_productive_surge(self):
        snap={"complete":False,"observed":NOW,"offerable":30,
              "ordinary":30,"nonvalue":20,"hard_value_offers":10,"gaps":{}}
        with patch.object(allocator.surge,"update",return_value=True):
            d=Desk()
            allocator.fill(d,{},NOW,snap)
            self.assertNotIn("value",d.kinds)
        self.add("L-meta-1",work_lane="posting",value_packet={"id":"L-meta-1"})
        with patch.object(allocator.surge,"update",return_value=False):
            d=Desk()
            allocator.fill(d,{},NOW,snap)
            self.assertNotIn("value",d.kinds)
        state.update("L-meta-1",work_lane="research")
        with patch.object(allocator.surge,"update",return_value=False):
            d=Desk([(True,"L-meta-9")])
            mem={}
            self.assertIn("L-meta-9",allocator.fill(d,mem,NOW,snap))
            self.assertEqual(d.kinds[0],"value")
            self.assertEqual(state.load("L-meta-1")["state"],"LEASED")
            self.assertEqual(d.releases,[])
            d2=Desk()
            allocator.fill(d2,mem,NOW+1,snap)
            self.assertNotIn("value",d2.kinds)
            d3=Desk()
            allocator.fill(d3,{},NOW,dict(snap,offerable=21,hard_value_offers=1))
            self.assertNotIn("value",d3.kinds)

    def quiet_snapshot(self, **kw):
        return dict({"complete":True,"observed":NOW-5,"ordinary":0,"offerable":12,
            "gaps":{"L-meta-1":{"points":900,"level":"open","held":0,"parallel":1}}},**kw)

    def test_quiet_frontier_uses_one_research_slot_without_ordinary_leases(self):
        d=Desk([(True,"L-meta-1")])
        mem={}
        self.assertEqual(allocator.fill(d,mem,NOW,self.quiet_snapshot()),["L-meta-1"])
        self.assertEqual(state.load("L-meta-1")["work_lane"],"research")
        self.assertEqual(allocator.fill(d,mem,NOW+5,self.quiet_snapshot()),[])
        self.assertEqual(d.calls,[(True,False,"open")])
        self.launch.assert_not_called()

    def test_quiet_uses_actual_hard_offers_not_nominal_open_rows(self):
        d=Desk([(True,"L-meta-1")])
        snap=self.quiet_snapshot(offerable_levels={"hard":12})
        self.assertEqual(allocator.fill(d,{},NOW,snap),["L-meta-1"])
        self.assertEqual(d.calls,[(True,False,"hard")])
        self.assertEqual(state.load("L-meta-1")["work_lane"],"research")
        self.launch.assert_not_called()

    def test_hard_probe_does_not_require_nominal_high_open_row(self):
        d=Desk([(True,"L-meta-1")])
        snap=self.quiet_snapshot(offerable_levels={"hard":12},gaps={})
        self.assertEqual(allocator.fill(d,{},NOW,snap),["L-meta-1"])
        self.assertEqual(d.calls,[(True,False,"hard")])

    def test_quiet_prefers_open_when_offerability_confirms_open(self):
        d=Desk([(True,"L-meta-1")])
        snap=self.quiet_snapshot(offerable_levels={"hard":11,"open":1})
        self.assertEqual(allocator.fill(d,{},NOW,snap),["L-meta-1"])
        self.assertEqual(d.calls,[(True,False,"open")])

    def test_quiet_probe_null_respects_cadence(self):
        d=Desk()
        mem={}
        self.assertEqual(allocator.fill(d,mem,NOW,self.quiet_snapshot()),[])
        self.assertEqual(allocator.fill(d,mem,NOW+30,self.quiet_snapshot()),[])
        self.assertEqual(d.calls,[(True,False,"open")])
        self.assertEqual(allocator.fill(d,mem,NOW+300,self.quiet_snapshot(observed=NOW+299)),[])
        self.assertEqual(d.calls,[(True,False,"open")]*2)

    def test_quiet_probe_needs_fresh_complete_available_observation(self):
        for snap in (self.quiet_snapshot(observed=NOW-61),self.quiet_snapshot(complete=False),
                     self.quiet_snapshot(offerable=0)):
            d=Desk()
            self.assertEqual(allocator.fill(d,{},NOW,snap),[])
            self.assertFalse(any(hard for hard,_,_ in d.calls))
        with patch.object(allocator.surge,"update",return_value=True):
            d=Desk()
            self.assertEqual(allocator.fill(d,{},NOW,self.quiet_snapshot()),[])
            self.assertEqual(d.calls,[])

    def test_quiet_probe_obeys_global_cooldown(self):
        d=Desk()
        with patch.object(desk,"retry_until",return_value=time.time()+100):
            self.assertEqual(allocator.fill(d,{},NOW,self.quiet_snapshot()),[])
        self.assertEqual(d.calls,[])

    def test_stock_fallback_requires_fresh_uncontested_offer(self):
        from missions.pnp.lbcert import ready
        class StockDesk(Desk):
            def _next_gap(self,hard=False,another=False,proof_of=None,level=None):
                self.calls.append((level,proof_of))
                if proof_of is None:return None
                return {"gap":{"id":proof_of,"statement":"True","module":"PEqualNP.Outside.L_meta_99",
                    "file":"lean/PEqualNP/Outside/L_meta_99.lean"},
                    "lease":{"id":"fixture","terms":{"points":51,"kind":"prove","level":"solid","race":False}}}
        d=StockDesk(); mem={}
        def offers(snapshot,mem,now,uncontested=False):
            self.assertTrue(uncontested)
            mem.setdefault("proof_of_attempts",{})
            return ["L-meta-99"]
        with patch.object(ready,"offers",side_effect=offers),patch.object(ready,"verified",return_value={"digest":"a"}),patch.object(allocator.competition,"observe",return_value={"L-meta-99":0}):
            self.assertEqual(allocator.fill(d,mem,NOW,{}),[])
            self.assertEqual(allocator.fill(d,mem,NOW+5,{}),[])
            self.assertEqual(allocator.fill(d,mem,NOW+5,{"complete":True}),["L-meta-99"])
        self.assertEqual(d.calls,[("solid",None),(None,"L-meta-99")])
        self.assertEqual(state.load("L-meta-99")["lease_terms"]["points"],51)

    def test_checked_stock_precedes_random_ordinary_work_only_outside_productive_surge(self):
        from missions.pnp.lbcert import ready
        snap={"complete":True,"observed":NOW,"ordinary":200,"offerable":200,"gaps":{}}
        for batch,recovery,expected in [(False,False,True),(True,True,True),(True,False,False)]:
            d=Desk();mem={}
            with patch.object(allocator.surge,"update",return_value=batch), \
                 patch.object(allocator.surge,"recovery",return_value=recovery), \
                 patch.object(ready,"offers",return_value=["L-meta-99"]), \
                 patch.object(allocator.competition,"fallback_target",return_value="L-meta-99"), \
                 patch.object(allocator,"ready_attempt",return_value=None) as target:
                allocator.fill(d,mem,NOW,snap)
                self.assertEqual(target.called,expected)
                if expected:self.assertEqual(target.call_args.args[-1],"checked_stock")
                self.assertEqual(d.calls,[(False,False,"solid")])

    def test_checked_stock_does_not_consume_fresh_reservation(self):
        from missions.pnp.lbcert import ready
        for i in range(4):self.add("L-meta-"+str(i+1))
        snap={"complete":True,"observed":NOW,"ordinary":200,"offerable":200,"gaps":{"L-meta-99":{"held":0,"parallel":1}}}
        d=Desk()
        with patch.object(allocator.surge,"update",return_value=False), \
             patch.object(allocator.freshness,"recent",return_value={"L-meta-99":NOW-2}), \
             patch.object(ready,"verified",return_value=None), \
             patch.object(ready,"offers",return_value=["L-meta-100"]), \
             patch.object(allocator.competition,"fallback_target",return_value="L-meta-100"), \
             patch.object(allocator,"ready_attempt") as target:
            self.assertEqual(allocator.fill(d,{},NOW,snap),[])
            target.assert_not_called()
            self.assertFalse(d.calls)

    def test_checked_candidate_does_not_preempt_fresh_slots(self):
        from missions.pnp.lbcert import ready
        d=Desk()
        with patch.object(ready,"verified",return_value={"digest":"a"}):
            self.assertIn("retained",allocator.proof_of_now("L-meta-99",d,NOW))
        self.assertEqual(d.releases,[])
        self.assertEqual(d.calls,[])

    def test_fresh_receipt_immediately_uses_have_proof(self):
        from missions.pnp.lbcert import ready
        class TargetDesk(Desk):
            def _next_gap(self,hard=False,another=False,proof_of=None,level=None):
                self.calls.append((level,proof_of))
                self.assert_target=proof_of
                return {"gap":{"id":proof_of,"statement":"True","module":"PEqualNP.Outside.L_meta_99",
                         "file":"lean/PEqualNP/Outside/L_meta_99.lean"},
                        "lease":{"id":"fixture","terms":{"points":351,"level":"hard","race":False}}}
        d=TargetDesk()
        with patch.object(ready,"verified",return_value={"at":NOW-1}),patch.object(ready,"competition",return_value={}),patch.object(allocator.freshness,"recent",return_value={"L-meta-99":NOW-10}),patch.object(allocator.frontier,"load",return_value={}),patch.object(allocator.fastlane,"submit_ready",return_value={"status":"queued"}) as send:
            self.assertEqual(allocator.proof_of_now("L-meta-99",d,NOW),"acquired")
            send.assert_called_once_with("L-meta-99")
        self.assertEqual(d.calls,[(None,"L-meta-99")])
        self.assertEqual(state.load("L-meta-99")["work_lane"],"posting")

    def test_fresh_ordinary_reserves_one_slot(self):
        d=Desk([(False,"L-meta-"+str(i)) for i in range(1,6)])
        with patch.object(allocator.freshness,"recent",return_value={"L-meta-99":NOW-10}):
            self.assertEqual(len(allocator.fill(d,{},NOW,{})),4)
        self.assertEqual(len(d.calls),4)

    def test_no_fast_target_for_known_rival_or_old_receipt(self):
        from missions.pnp.lbcert import ready
        d=Desk()
        with patch.object(ready,"verified",return_value={"at":NOW-1}),patch.object(ready,"competition",return_value={"L-meta-99":1}),patch.object(allocator.freshness,"recent",return_value={"L-meta-99":NOW-10}):
            self.assertIn("contested",allocator.proof_of_now("L-meta-99",d,NOW))
        self.assertEqual(d.calls,[])
        self.assertFalse(allocator.freshness.fresh("L-meta-99",{"at":NOW-121},{"L-meta-99":NOW-200},NOW))
        self.assertTrue(allocator.freshness.available("L-meta-99",{"complete":True,"observed":NOW-30,"gaps":{}},NOW-10))
        self.assertFalse(allocator.freshness.available("L-meta-99",{"complete":True,"observed":NOW-5,"gaps":{}},NOW-10))

    def test_fresh_event_honors_server_backoff_before_release(self):
        from missions.pnp.lbcert import ready
        d=Desk()
        with patch.object(ready,"verified",return_value={"at":NOW-1}),patch.object(ready,"competition",return_value={}),patch.object(allocator.freshness,"recent",return_value={"L-meta-99":NOW-10}),patch.object(allocator.frontier,"load",return_value={}),patch.object(desk,"retry_until",return_value=time.time()+60):
            self.assertEqual(allocator.proof_of_now("L-meta-99",d,NOW),"desk backoff")
        self.assertEqual(d.calls,[])
        self.assertEqual(d.releases,[])

    def test_null_backoff_and_new_ordinary_signal(self):
        d=Desk();mem={}
        allocator.fill(d,mem,NOW,{"ordinary":0})
        self.assertEqual(d.calls,[(False,False,"solid")])
        allocator.fill(d,mem,NOW+30,{"ordinary":0})
        self.assertEqual(len(d.calls),1)
        allocator.fill(d,mem,NOW+60,{"ordinary":1})
        self.assertEqual(d.calls[-1],(False,False,"solid"))
        self.assertEqual(len(d.calls),2)
        allocator.fill(d,mem,NOW+181,{})
        self.assertEqual(len(d.calls),3)

    def test_server_backoff_overrides_positive_frontier(self):
        d=Desk()
        with patch.object(desk,"retry_until",return_value=time.time()+60):
            self.assertEqual(allocator.fill(d,{},NOW,{"ordinary":200}),[])
        self.assertEqual(d.calls,[])

    def test_publication_does_not_occupy_slots(self):
        self.add(state="PR_OPEN",pr_number=42)
        self.add("L-meta-2",state="REJECTED",pr_number=43)
        self.add("L-meta-3",state="SIGNED")
        self.assertEqual([r["gap_id"] for r in cli.held_records()],["L-meta-3"])

    def test_missing_workers_do_not_release_leases(self):
        now=time.time()
        # Young leases (< the desk's 20 minutes): a missing worker alone never releases.
        for i in range(1,6):
            self.add("L-meta-"+str(i),lease_expires_at=now+1200,lease_obtained_at=now-600)
        d=Desk()
        with patch.object(allocator,"bound_roster",return_value=(set(),set())), \
             patch.object(allocator.frontier,"refresh",return_value={}):
            result=allocator.tick(d,now=now)
        self.assertEqual(result["held"],5)
        self.assertEqual(result["released"],[])
        self.assertFalse(d.releases)

    def test_fastlane_cycles_oldest_research_lease(self):
        # Fast lane rule 3: research may hold at most MAX-2 slots; release the oldest one past
        # twenty minutes, one per tick, never with an unknown worker roster.
        from missions.pnp import fastlane
        now=time.time()
        for i in range(1,6):
            self.add("L-meta-"+str(i),lease_expires_at=now+1200,lease_obtained_at=now-3600+i*60)
        d=Desk()
        self.assertEqual(fastlane.tick(d,{},now,roster_known=False)["released"],[])
        chosen=focus.current()["gap_id"]
        oldest=[g for g in ["L-meta-"+str(i) for i in range(1,6)] if g!=chosen][0]
        self.assertEqual(fastlane.tick(d,{},now,roster_known=True)["released"],[oldest])  # focus is protected
        self.assertEqual(len(cli.held_records()),4)

    def test_single_stable_focus_and_rotation(self):
        hard = self.add(acquisition_hard=True)
        ordinary = self.add("L-meta-2",acquisition_hard=False)
        self.assertEqual(focus.choose([hard,ordinary],now=NOW),ordinary)
        self.assertEqual(focus.choose([hard,ordinary],focus.key(hard),now=NOW),hard)
        hard["queued_lease"]=hard["lease"]
        self.assertEqual(focus.choose([hard,ordinary],focus.key(hard),now=NOW),ordinary)
        correction = self.add("L-meta-3",state="PR_OPEN",pr_number=42,local_check_status="failed")
        self.assertEqual(focus.choose([hard,ordinary,correction],now=NOW),correction)
        self.assertEqual(focus.choose([hard,ordinary,correction],focus.key(ordinary),now=NOW),ordinary)

    def test_independent_parallel_workspaces_same_exact_lease(self):
        rec = self.add()
        a = Path(assignment.prepare(rec["gap_id"],checkout=False,worker="construction")["cwd"])
        b = Path(assignment.prepare(rec["gap_id"],checkout=False,worker="formalization")["cwd"])
        self.assertNotEqual(a,b)
        self.assertEqual(assignment.binding(a/"lean"),focus.key(rec))
        self.assertEqual(assignment.binding(b),focus.key(rec))
        state.transition(rec["gap_id"],"STALE")
        state.reacquire(rec["gap_id"],lease="fresh")
        c = Path(assignment.prepare(rec["gap_id"],checkout=False,worker="construction")["cwd"])
        self.assertNotEqual(a,c)
        self.assertEqual(assignment.binding(c),(rec["gap_id"],"fresh"))
        self.assertEqual(assignment.binding(a),focus.key(rec))
        with self.assertRaises(ValueError):
            assignment.prepare(rec["gap_id"],checkout=False,worker="../other")

    def test_revision_churn_does_not_override_null_backoff(self):
        d=Desk();mem={}
        allocator.fill(d,mem,NOW,{"ordinary":1,"source_updated_at":"a"})
        allocator.fill(d,mem,NOW+30,{"ordinary":1,"source_updated_at":"b"})
        self.assertEqual(d.calls,[(False,False,"solid")])
        allocator.fill(d,mem,NOW+121,{"ordinary":1,"source_updated_at":"c"})
        self.assertEqual(len(d.calls),2)

    def test_raw_next_is_not_a_diagnostic(self):
        d = desk.Desk()
        with patch.object(d, "_call") as wire:
            with self.assertRaises(desk.DeskError):
                d.next_gap()
            wire.assert_not_called()

    def test_manual_acquisition_excluded_by_live_allocator(self):
        fd = os.open(os.path.join(config.STATE_ROOT, "allocator-loop.lock"),
                     os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            with patch.object(cli.desk_mod, "Desk") as factory:
                self.assertEqual(cli.cmd_acquire(SimpleNamespace(hard=False, another=True)),2)
                factory.assert_not_called()
        finally:
            os.close(fd)

    def test_staff_batch_adopts_running_and_starts_new_once(self):
        rec = self.add(lease_expires_at=time.time()+1200)
        a = Path(assignment.prepare(rec["gap_id"],checkout=False,worker="existing")["cwd"])
        calls = []
        def fake_antonina(*args):
            calls.append(args)
            if args[0] == "new":
                return "new-agent-id"
            if args[0] == "run":
                return json.dumps({"state":"running"})
            raise AssertionError(args)
        with patch.object(staff,"roster",return_value=[{"id":"running-id","cwd":str(a),"state":"running"}]), \
             patch.object(staff,"antonina",side_effect=fake_antonina), \
             patch.object(staff.gitctl,"ensure_mirror",return_value="base") as fetch, \
             patch.object(staff.assignment,"prepare",wraps=assignment.prepare) as original:
            def prepare(gap, checkout=True, worker=None, base=None):
                return original._mock_wraps(gap,checkout=False,worker=worker)
            original.side_effect=prepare
            result=staff.dispatch(rec["gap_id"],[("existing","reuse"),("fresh","new proof")])
        self.assertEqual([r["status"] for r in result],["already running","started"])
        self.assertEqual([c[0] for c in calls],["new","run"])
        fetch.assert_called_once()
        self.assertIn(rec["statement"], calls[1][calls[1].index("--prompt")+1])

    def test_staff_rejects_reserve_and_unknown_roster(self):
        a=self.add(acquisition_hard=False,lease_expires_at=time.time()+1200)
        b=self.add("L-meta-2",acquisition_hard=True,lease_expires_at=time.time()+1200)
        with patch.object(staff,"antonina") as run:
            with self.assertRaises(ValueError):
                staff.dispatch(b["gap_id"],[("x","prove")])
            with patch.object(staff,"roster",side_effect=ValueError("unknown")):
                with self.assertRaises(ValueError):
                    staff.dispatch(a["gap_id"],[("x","prove")])
            run.assert_not_called()

    # --- Staffing roster lookup: speed, idempotence, fail-closed ----------------

    def roster_wire(self, pages):
        """Fake the read-only `antonina agent list` pages plus new/run."""
        calls = []
        def fake(*args):
            calls.append(args)
            if args[0] == "list":
                page = int(args[args.index("--page") + 1])
                return json.dumps({"agents": pages.get(page, []), "unreadable": []})
            if args[0] == "new":
                return "created-agent"
            if args[0] == "run":
                return json.dumps({"state": "running"})
            raise AssertionError(args)
        return fake, calls

    def staffed(self, gap, worker="general"):
        """Prepare a deterministic bound workspace without any real git work."""
        path = Path(assignment.prepare(gap, checkout=False, worker=worker)["cwd"])
        return path, patch.object(staff.assignment, "prepare",
                                  return_value={"cwd": str(path)})

    def test_roster_dedups_cross_page_repeats_but_fails_closed(self):
        # An insertion shifts the offset window: "b" shows up on pages 1 and 2.
        page1 = [{"id": "id-%d" % i, "cwd": "/w/%d" % i, "state": "idle"}
                 for i in range(99)]
        page1.append({"id": "b", "cwd": "/w/b", "state": "idle"})
        page2 = [{"id": "b", "cwd": "/w/b", "state": "idle"},
                 {"id": "c", "cwd": "/w/c", "state": "failed"}]
        wire, _ = self.roster_wire({1: page1, 2: page2})
        with patch.object(staff, "antonina", side_effect=wire):
            ids = [a["id"] for a in staff.roster()]
        self.assertEqual(len(ids), 101)
        self.assertEqual(ids.count("b"), 1)          # race duplicate collapsed
        self.assertIn("c", ids)

        # A duplicate *within one page* is corruption, not an insertion race.
        wire, _ = self.roster_wire({1: [{"id": "a"}, {"id": "a"}]})
        with patch.object(staff, "antonina", side_effect=wire):
            with self.assertRaisesRegex(ValueError, "inconsistent agent roster"):
                staff.roster()

        # An unreadable registry is never an empty registry.
        with patch.object(staff, "antonina",
                          return_value=json.dumps({"agents": [], "unreadable": ["x"]})):
            with self.assertRaisesRegex(ValueError, "agent roster unavailable"):
                staff.roster()

    def test_staff_reuses_idle_workspace_exactly(self):
        rec = self.add(lease_expires_at=time.time() + 1200)
        path, prepare = self.staffed(rec["gap_id"])
        idle = {"id": "idle-agent", "cwd": str(path), "state": "clearexit"}
        wire, calls = self.roster_wire({1: [idle]})
        with prepare, patch.object(staff, "antonina", side_effect=wire):
            result = staff.dispatch(rec["gap_id"], [("general", "prove")])
        self.assertEqual([r["status"] for r in result], ["started"])
        self.assertEqual(result[0]["id"], "idle-agent")
        runs = [c for c in calls if c[0] == "run"]
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0][runs[0].index("--id") + 1], "idle-agent")
        self.assertEqual(Path(runs[0][runs[0].index("--cwd") + 1]).resolve(),
                         path.resolve())
        self.assertFalse([c for c in calls if c[0] == "new"])

    def test_staffing_decision_logged_once_in_existing_event_log(self):
        """Routine staffing is a timestamped local event, never a Git delivery."""
        rec = self.add(lease_expires_at=time.time() + 1200)
        path, prepare = self.staffed(rec["gap_id"])
        idle = {"id": "staff-agent-1", "cwd": str(path), "state": "clearexit"}
        wire, _ = self.roster_wire({1: [idle]})
        events = Path(state.events_path(rec["gap_id"]))
        before = events.read_text()
        with prepare, patch.object(staff, "antonina", side_effect=wire):
            result = staff.dispatch(rec["gap_id"],
                                    [("general", "study checked lemmas")])
        self.assertEqual([r["status"] for r in result], ["started"])
        after = events.read_text()
        self.assertTrue(after.startswith(before))
        added = [json.loads(line) for line in after[len(before):].splitlines()]
        self.assertEqual(len(added), 1)
        event = added[0]
        self.assertEqual(event["kind"], "staffing")
        self.assertRegex(event["at"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
        self.assertEqual(event["detail"]["workers"], [
            {"label": "general", "agent": "staff-agent-1",
             "approach": "study checked lemmas"}])
        # Adopting an already-running worker is not a new decision: no entry.
        running = {"id": "staff-agent-1", "cwd": str(path), "state": "running"}
        wire, _ = self.roster_wire({1: [running]})
        with prepare, patch.object(staff, "antonina", side_effect=wire):
            result = staff.dispatch(rec["gap_id"],
                                    [("general", "study checked lemmas")])
        self.assertEqual([r["status"] for r in result], ["already running"])
        self.assertEqual(events.read_text(), after)
        # No delivery branch, dated records/research report or integration.
        self.assertFalse((Path(self.tmp.name) / "records").exists())

    def test_staffing_log_failure_cannot_replay_a_started_worker(self):
        """The audit append is best effort, never a dispatch liveness gate."""
        rec = self.add(lease_expires_at=time.time() + 1200)
        path, prepare = self.staffed(rec["gap_id"])
        idle = {"id": "log-fail-agent", "cwd": str(path), "state": "clearexit"}
        wire, calls = self.roster_wire({1: [idle]})
        with prepare, patch.object(staff, "antonina", side_effect=wire), \
             patch.object(staff.state, "event", side_effect=OSError("read-only state")):
            result = staff.dispatch(rec["gap_id"], [("general", "prove")])
        self.assertEqual([r["status"] for r in result], ["started"])
        self.assertEqual(result[0]["id"], "log-fail-agent")
        runs = [c for c in calls if c[0] == "run"]
        self.assertEqual(len(runs), 1)                      # no replay
        self.assertEqual(runs[0][runs[0].index("--id") + 1], "log-fail-agent")

    def test_baseline_idempotent_and_one_roster_fetch_per_pass(self):
        a = self.add(lease_expires_at=time.time() + 1200)
        b = self.add("L-meta-2", lease_expires_at=time.time() + 1200)
        pa, prepare_a = self.staffed(a["gap_id"])
        pb, prepare_b = self.staffed(b["gap_id"])
        wire, calls = self.roster_wire({1: [
            {"id": "live-a", "cwd": str(pa), "state": "running"},
            {"id": "live-b", "cwd": str(pb), "state": "running"},
        ]})
        with prepare_a, prepare_b, \
             patch.object(staff, "antonina", side_effect=wire), \
             patch.object(staff, "roster", wraps=staff.roster) as roster_spy:
            first = staff.baseline()
            second = staff.baseline()
        # Two passes over two live gaps: one pagination per pass, not four.
        self.assertEqual(roster_spy.call_count, 2)
        for out in (first, second):
            self.assertEqual([r["status"] for r in out],
                             ["already running", "already running"])
        self.assertFalse([c for c in calls if c[0] in ("new", "run")])

    def test_pagination_race_does_not_spawn_duplicate_worker(self):
        rec = self.add(lease_expires_at=time.time() + 1200)
        path, prepare = self.staffed(rec["gap_id"])
        page1 = [{"id": "id-%d" % i, "cwd": "/w/%d" % i, "state": "idle"}
                 for i in range(99)]
        page1.append({"id": "bound", "cwd": str(path), "state": "running"})
        page2 = [{"id": "bound", "cwd": str(path), "state": "running"},
                 {"id": "tail", "cwd": "/w/tail", "state": "idle"}]
        wire, calls = self.roster_wire({1: page1, 2: page2})
        with prepare, patch.object(staff, "antonina", side_effect=wire):
            result = staff.dispatch(rec["gap_id"], [("general", "prove")])
        self.assertEqual([r["status"] for r in result], ["already running"])
        self.assertEqual(result[0]["id"], "bound")
        self.assertFalse([c for c in calls if c[0] in ("new", "run")])

    def test_staff_refuses_duplicate_and_uncertain_workers(self):
        rec = self.add(lease_expires_at=time.time() + 1200)
        path, prepare = self.staffed(rec["gap_id"])
        dupes = [{"id": "one", "cwd": str(path), "state": "running"},
                 {"id": "two", "cwd": str(path), "state": "running"}]
        wire, calls = self.roster_wire({1: dupes})
        with prepare, patch.object(staff, "antonina", side_effect=wire):
            result = staff.dispatch(rec["gap_id"], [("general", "prove")])
        self.assertEqual([r["status"] for r in result], ["deferred"])
        self.assertIn("duplicate worker", result[0]["detail"])

        uncertain = [{"id": "one", "cwd": str(path), "state": "provisioning"}]
        wire, calls = self.roster_wire({1: uncertain})
        with prepare, patch.object(staff, "antonina", side_effect=wire):
            result = staff.dispatch(rec["gap_id"], [("general", "prove")])
        self.assertEqual([r["status"] for r in result], ["deferred"])
        self.assertIn("uncertain worker state", result[0]["detail"])
        self.assertFalse([c for c in calls if c[0] in ("new", "run")])

    def portfolio_fixture(self, **fields):
        now = time.time()
        a = self.add(acquisition_hard=True,lease_obtained_at=now-1500,
                     lease_expires_at=now+1200)
        b = self.add("L-meta-2",acquisition_hard=False,lease_obtained_at=now-1500,
                     lease_expires_at=now+1200, **fields)
        mem = {"focus":list(focus.key(a))}
        state.atomic_write(allocator.memory_path(), json.dumps(mem))
        return a,b,mem

    def test_portfolio_switch_parks_previous_focus_and_keeps_lease(self):
        a,b,mem = self.portfolio_fixture()
        with patch.object(allocator.status,"workers",return_value={"agents":[],"coverage":"complete"}):
            self.assertEqual(len(portfolio.view()["leases"]),2)
        decision=portfolio.submit("switch",b["gap_id"],support.attempt(b),
                                  "checked lemma and witness","a requires new theorem; b has explicit witness",
                                  a["gap_id"],support.attempt(a))
        portfolio.apply_switch(mem,time.time())
        self.assertEqual(mem["focus"],list(focus.key(b)))
        self.assertEqual(state.load(b["gap_id"])["state"],"LEASED")
        self.assertEqual(mem["last_switch"]["id"],decision["id"])
        self.assertEqual(state.load(a["gap_id"])["state"],"LEASED")
        portfolio.apply_switch(mem,time.time())
        self.assertEqual(mem["focus"],list(focus.key(b)))

    def test_portfolio_switch_to_correction_is_revision_bound(self):
        a,b,mem=self.portfolio_fixture()
        c=state.create("L-meta-3",state="PR_OPEN",lease="old-correction",statement="True",
                       pr_number=42,commit_sha="a"*40,local_check_status="failed",
                       external_verdict="pending",lease_expires_at=0)
        with patch.object(allocator.status,"workers",return_value={"agents":[],"coverage":"complete"}):
            self.assertEqual(portfolio.view()["corrections"][0]["gap"],c["gap_id"])
        with self.assertRaises(ValueError):
            portfolio.submit("release",c["gap_id"],support.attempt(c),"failed check","release")
        portfolio.submit("switch",c["gap_id"],support.attempt(c),"exact checker failure",
                         "repair likely high value",a["gap_id"],support.attempt(a))
        state.update(c["gap_id"],commit_sha="b"*40)
        portfolio.apply_switch(mem,time.time())
        self.assertTrue(mem["last_switch"]["outcome"].startswith("obsolete"))
        c=state.load(c["gap_id"])
        portfolio.submit("switch",c["gap_id"],support.attempt(c),"new exact failure",
                         "repair likely high value",a["gap_id"],support.attempt(a))
        portfolio.apply_switch(mem,time.time())
        self.assertEqual(mem["focus"],list(focus.key(c)))
        self.assertEqual(state.load(a["gap_id"])["state"],"LEASED")

    def test_portfolio_can_switch_from_posting_lane_correction(self):
        # focus.choose() keeps any eligible correction focus forever; the only
        # escape is portfolio switch. REJECTED corrections are posting-lane
        # records, so the exact correction identity must remain switchable or
        # the mission stalls on an exhausted correction with no way out.
        a,b,mem = self.portfolio_fixture()
        c = state.create("L-meta-3", state="REJECTED", lease="old-correction",
                         statement="False", pr_number=99, commit_sha="a"*40,
                         local_check_status="failed", external_verdict="REJECTED",
                         work_lane="posting", lease_expires_at=0)
        att = support.attempt(c)
        self.assertTrue(focus.correction(c))
        self.assertEqual(portfolio.record("L-meta-3", att, allow_correction=True)["gap_id"], "L-meta-3")
        mem["focus"] = list(focus.key(c))
        state.atomic_write(allocator.memory_path(), json.dumps(mem))
        self.assertEqual(focus.key(focus.current()), focus.key(c))
        portfolio.submit("switch", b["gap_id"], support.attempt(b),
                         "checked witness", "live research lease is provable",
                         c["gap_id"], att)
        portfolio.apply_switch(mem, time.time())
        self.assertEqual(mem["focus"], list(focus.key(b)))
        self.assertEqual(mem["last_switch"]["outcome"], "applied")

    def test_portfolio_rejects_switch_after_source_reacquired(self):
        a,b,mem=self.portfolio_fixture()
        portfolio.submit("switch",b["gap_id"],support.attempt(b),"lemma","b substantially easier",
                         a["gap_id"],support.attempt(a))
        state.transition(a["gap_id"],"STALE")
        state.reacquire(a["gap_id"],lease="replacement",lease_expires_at=time.time()+1200)
        portfolio.apply_switch(mem,time.time())
        self.assertTrue(mem["last_switch"]["outcome"].startswith("obsolete"))
        self.assertEqual(mem["focus"],list(focus.key(a)))

    def test_evaluator_releases_with_other_and_refills(self):
        a,b,mem=self.portfolio_fixture()
        mem.update(last_null_hard=time.time(),last_null_ordinary=time.time())
        portfolio.submit("release",b["gap_id"],support.attempt(b),"failed proof routes","requires independent major lower bound")
        d=Desk()
        self.assertEqual(portfolio.apply_release(d,mem,time.time()),[b["gap_id"]])
        self.assertEqual(d.releases,[(b["lease"],"other")])
        self.assertEqual(state.load(b["gap_id"])["state"],"RELEASED")
        self.assertNotIn("last_null_ordinary",mem)
        self.assertEqual(portfolio.apply_release(d,mem,time.time()),[])
        self.assertEqual(len(d.releases),1)

    def test_evaluator_protects_queued_candidate_and_hard_minimum(self):
        a,b,mem=self.portfolio_fixture()
        state.update(a["gap_id"],lease_obtained_at=time.time())
        with self.assertRaises(ValueError):
            portfolio.submit("release",a["gap_id"],support.attempt(a),"evidence","reason")
        portfolio.submit("release",b["gap_id"],support.attempt(b),"evidence","reason")
        state.update(b["gap_id"],state="CANDIDATE_READY",queued_lease=b["lease"])
        d=Desk()
        self.assertEqual(portfolio.apply_release(d,mem,time.time()),[])
        self.assertFalse(d.releases)
        self.assertTrue(mem["last_release"]["outcome"].startswith("obsolete"))

    def test_evaluator_does_not_release_reacquired_lease(self):
        a,b,mem=self.portfolio_fixture()
        portfolio.submit("release",b["gap_id"],support.attempt(b),"evidence","reason")
        state.transition(b["gap_id"],"STALE")
        state.reacquire(b["gap_id"],lease="fresh",lease_expires_at=time.time()+1200)
        d=Desk()
        self.assertEqual(portfolio.apply_release(d,mem,time.time()),[])
        self.assertFalse(d.releases)
        self.assertEqual(state.load(b["gap_id"])["lease"],"fresh")

    def test_baseline_staffs_every_live_gap(self):
        a,b,mem=self.portfolio_fixture()
        self.add("L-meta-3",state="CANDIDATE_READY",queued_lease="q")
        with patch.object(staff,"dispatch",return_value=[{"status":"started"}]) as dispatch:
            result=staff.baseline()
        self.assertEqual({r["gap"] for r in result},{a["gap_id"],b["gap_id"]})
        self.assertTrue(all(c.args[1][0][0]=="general" for c in dispatch.call_args_list))
        self.assertTrue(staff.current_matches(b,general=True))
        self.assertFalse(staff.current_matches(b))

    def test_general_findings_available_to_peers_and_evaluators(self):
        a,b,mem=self.portfolio_fixture()
        general=Path(assignment.prepare(b["gap_id"],checkout=False,worker="general")["cwd"])
        specialist=Path(assignment.prepare(b["gap_id"],checkout=False,worker="search")["cwd"])
        self.assertTrue(assignment.general(general))
        self.assertFalse(assignment.general(specialist))
        note=support.finding("artifact.md","Specific checked proof route.",cwd=general)
        other=support.finding("search.py","A distinct search result.",cwd=specialist)
        self.assertEqual({x["id"] for x in support.findings(b)},{note["id"],other["id"]})
        with patch.object(allocator.status,"workers",return_value={"agents":[{"id":"gen","title":"general","cwd":str(general)}],"coverage":"complete"}):
            row=next(r for r in portfolio.view()["leases"] if r["gap"]==b["gap_id"])
        self.assertEqual(row["workers"][0]["role"],"general")
        self.assertIn("antonina agent log --id gen",row["workers"][0]["log_command"])
        self.assertEqual(len(row["findings"]),2)
        state.transition(b["gap_id"],"STALE")
        state.reacquire(b["gap_id"],lease="fresh",lease_expires_at=time.time()+1200)
        self.assertEqual(support.findings(state.load(b["gap_id"])),[])
        with self.assertRaises(ValueError):
            support.finding("x","old attempt",cwd=general)

    def test_duplicate_never_churns(self):
        self.add()
        d=Desk([(False,"L-meta-1"),(True,None)])
        self.assertEqual(allocator.fill(d,{},NOW,{}),[])
        self.assertFalse(d.releases)
        self.assertEqual(len(cli.held_records()),1)


if __name__=="__main__":
    unittest.main(verbosity=2)
