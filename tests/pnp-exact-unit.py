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
    def test_top_k_has_exact_full_order_with_invalid_stock(self):
        import random
        rng=random.Random(113)
        for _ in range(30):
            ids=[f"L-meta-{i}" for i in range(100,150)]
            cat={g:dict(id=g,kind="ordinary",offerable_now=True,held_now=False,pr_open=0) for g in ids}
            snap=dict(self.snap,gaps={g:dict(held=0,parallel=1,points=rng.randrange(10)) for g in ids})
            seen={g:self.now-rng.randrange(4) for g in ids if rng.randrange(3)==0}
            stocked={g for g in ids if rng.randrange(2)}
            # Equal first-observation times and invalid markers exercise the
            # demotion from optimistically stocked to unstocked.
            with patch.object(exact_target,"catalogue",return_value=cat),patch.object(exact_target.freshness,"recent",return_value=seen),patch.object(exact_target,"local_eligible",return_value=True),patch.object(exact_target,"identity",side_effect=lambda q:q["id"]),patch.object(exact_target,"ordinary_source",side_effect=lambda q:q["id"] in stocked),patch.object(ready,"directory") as ordinary,patch.object(exact_target,"directory") as value_dir,patch("missions.pnp.fastlane.concrete",return_value=True):
                ordinary.return_value.glob.return_value=[Path(g+".status") for g in ids]
                value_dir.return_value.glob.return_value=[]
                expected=sorted((g for g in ids if g in seen or g in stocked),
                    key=lambda g:(g not in seen,-seen.get(g,0),g not in stocked,0,-snap["gaps"][g]["points"],g))
                full=exact_target.offers(snap,{},self.now)
                self.assertEqual([q["gid"] for q in full],expected)
                for limit in (1,5,12):
                    self.assertEqual(exact_target.offers(snap,{},self.now,limit=limit),full[:limit])
                fresh=exact_target.offers(snap,{},self.now,True)
                self.assertEqual(exact_target.offers(snap,{},self.now,True,limit=5),fresh[:5])

    def test_old_probe_history_survives_multiple_desk_cooldowns(self):
        ids=[f"L-meta-{i}" for i in range(100,160)]
        cat={g:dict(id=g,kind="ordinary",offerable_now=True,held_now=False,pr_open=0) for g in ids}
        snap=dict(self.snap,gaps={g:dict(held=0,parallel=1,points=160-i) for i,g in enumerate(ids)})
        mem={};observed=[]
        def probe(gids,diagnostic=None):
            observed.extend(gids)
            return {g:1 for g in gids}
        with patch.object(exact_target,"catalogue",return_value=cat),patch.object(exact_target.freshness,"recent",return_value={}),patch.object(exact_target,"local_eligible",return_value=True),patch.object(exact_target,"identity",side_effect=lambda q:q["id"]),patch.object(exact_target,"ordinary_source",return_value=True),patch.object(ready,"directory") as ordinary,patch.object(exact_target,"directory") as value_dir,patch.object(exact_target.competition,"observe",side_effect=probe),patch.object(exact_target,"probe_hint",return_value=True):
            ordinary.return_value.glob.return_value=[Path(g+".status") for g in ids]
            value_dir.return_value.glob.return_value=[]
            for step in range(4):
                now=self.now+step*1801
                self.assertIsNone(exact_target.choose(dict(snap,observed=now),mem,now))
            self.assertEqual(observed,ids)
            self.assertEqual(len(mem["exact_unit_probed"]),60)

    def test_probe_hint_rejects_unusable_old_stock(self):
        key=(True,0,False,0,0,GID)
        q=dict(id=GID,kind="ordinary")
        root=ready.directory();root.mkdir(parents=True,exist_ok=True)
        (root/(GID+".status")).write_text("unsupported")
        (root/(GID+".lean")).write_text("placeholder")
        self.assertFalse(exact_target.probe_hint(key,q))
        (root/(GID+".status")).write_text("generated")
        self.assertTrue(exact_target.probe_hint(key,q))
        (root/(GID+".lean")).unlink()
        self.assertFalse(exact_target.probe_hint(key,q))

    def test_exact_stock_checks_shared_provenance_before_validation(self):
        from missions.pnp.lbcert import cache_policy
        q=dict(id=GID,kind="ordinary",statement="True")
        key=(True,0,False,0,0,GID)
        root=ready.directory();root.mkdir(parents=True,exist_ok=True)
        marker=root/(GID+".status");source=root/(GID+".lean")
        raw=b"candidate";source.write_bytes(raw)
        routes=[("fixture","version")]
        with patch.object(cache_policy.plugins,"families_of",return_value=routes),patch.object(cache_policy.ready,"verified",return_value=None),patch.object(exact_target.validate,"validate") as validate:
            marker.write_text("generated plugin nonmono6 obsolete")
            self.assertFalse(exact_target.probe_hint(key,q))
            self.assertFalse(exact_target.ordinary_source(q))
            validate.assert_not_called()
            marker.write_text(cache_policy.success_marker("generated",routes,"fixture",raw))
            self.assertTrue(exact_target.probe_hint(key,q))
            self.assertTrue(exact_target.ordinary_source(q))
            validate.assert_called_once_with(q,raw)
            source.write_bytes(b"changed")
            self.assertFalse(exact_target.ordinary_source(q))
            validate.assert_called_once_with(q,raw)

    def test_rival_first_wider_probe_avoids_contested_source_validation(self):
        ids=[f"L-meta-{i}" for i in range(100,115)]
        q=[((True,0,False,0,0,g),dict(id=g)) for g in ids]
        mem={}
        def validate_one(key,row):
            self.assertEqual(row["id"],ids[-1])
            return key,dict(gid=row["id"],value=False,identity="fixture")
        with patch.object(exact_target,"pending",return_value=q),patch.object(exact_target,"probe_hint",return_value=True),patch.object(exact_target.competition,"observe",return_value={g:int(g!=ids[-1]) for g in ids}) as obs,patch.object(exact_target,"materialize",side_effect=validate_one) as valid:
            target=exact_target.choose(self.snap,mem,self.now)
        self.assertEqual(target["gid"],ids[-1])
        obs.assert_called_once_with(ids,diagnostic={})
        self.assertEqual(valid.call_count,1)
        self.assertEqual(len(mem["exact_unit_probed"]),14)

    def test_zero_rival_invalid_stock_does_not_block_valid_candidate(self):
        ids=["L-meta-1","L-meta-2"]
        q=[((True,0,False,0,0,g),dict(id=g)) for g in ids]
        mem={}
        def check(key,row):
            return None if row["id"]==ids[0] else (key,dict(gid=row["id"],value=False,identity="fixture"))
        with patch.object(exact_target,"pending",return_value=q),patch.object(exact_target,"probe_hint",return_value=True),patch.object(exact_target.competition,"observe",return_value=dict.fromkeys(ids,0)),patch.object(exact_target,"materialize",side_effect=check):
            self.assertEqual(exact_target.choose(self.snap,mem,self.now)["gid"],ids[1])
        self.assertEqual(mem["exact_unit_probed"][ids[0]],self.now)

    def test_choose_all_returns_every_rival_free_unit_best_first(self):
        ids=["L-meta-%d"%i for i in range(1,6)]
        q=[((False,i,False,0,0,g),dict(id=g)) for i,g in enumerate(ids)]
        mem={}
        counts={g:(1 if g==ids[1] else 0) for g in ids}
        with patch.object(exact_target,"pending",return_value=q),patch.object(exact_target,"probe_hint",return_value=True),patch.object(exact_target.competition,"observe",return_value=counts),patch.object(exact_target,"materialize",side_effect=lambda key,row:(key,dict(gid=row["id"],value=False,identity="x"))):
            found=exact_target.choose_all(self.snap,mem,self.now)
        self.assertEqual([t["gid"] for t in found],[ids[0]]+ids[2:])
        self.assertTrue(all(t["rival_observed"]==self.now for t in found))
        # The probe cadence is the faster one but still enforced.
        self.assertEqual(exact_target.choose_all(self.snap,mem,self.now+exact_target.PROBE_GAP-1),[])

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

    def test_six_stock_exact_permutation_replays_literal_and_bytes(self):
        from missions.pnp.lbcert import value_audit
        _,_,census,_=value_audit.engines()
        import emit
        t=1<<63
        f=f"PEqualNP.MetaComplexity.HasCircuitSize 6 (fun x : Fin 6 → Bool => ({t} : ℕ).testBit (PEqualNP.MetaComplexity.tableIndex x))"
        p=dict(self.packet,template=f+" @@VALUE@@ ∧ ∀ t : ℕ, "+f+" t → @@VALUE@@ ≤ t")
        fact=dict(n=6,table=t,lower=5,kind="exact",source="lean/PEqualNP/Outside/V_meta_42__k5.lean",blob="b"*40)
        row=dict(gid=GID,table=t,lower=5,upper=5,chain=[dict(kind="source",n=6,table=t,fact=fact)])
        witness=([("and",[0,1])]+[("and",[i,i+4]) for i in range(2,6)],10)
        def fixture(mirror,rev,source,root):
            # Static-emitter fixture only; never send to Lean or the desk.
            return "import PEqualNP.Defs\n-- Exact base "+source["source"]+" blob "+source["blob"]+".\nnamespace "+root+"\n"
        with patch.object(emit,"read_exact_base",side_effect=fixture),patch.object(value_audit,"source_fact",return_value=fact),patch.object(exact_target.subprocess,"run"):
            _,raw,_=emit.build("fixture","a"*40,row,p,certificate=witness)
            exact_target.stage(p,raw,"fixture","a"*40)
            self.assertEqual(exact_target.value_source(p),(5,raw))
            self.assertIsNone(ready.verified(GID))
            with self.assertRaises(ValueError):
                value_audit.audit(p,raw+b"\n","fixture","a"*40)
            with self.assertRaises(ValueError):
                emit.build("fixture","a"*40,row,p,certificate=(witness[0],0))
            with patch.object(value_audit,"source_fact",return_value=dict(fact,table=t|1)):
                with self.assertRaises(ValueError):
                    value_audit.audit(p,raw,"fixture","a"*40)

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
