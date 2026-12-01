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
        ids=[f"L-meta-{i}" for i in range(100,120)]
        cat={g:dict(id=g,kind="ordinary",offerable_now=True,held_now=False,pr_open=0) for g in ids}
        snap=dict(self.snap,gaps={g:dict(held=0,parallel=1,points=120-i) for i,g in enumerate(ids)})
        mem={};observed=[]
        def probe(gids,diagnostic=None):
            observed.extend(gids)
            return {g:1 for g in gids}
        with patch.object(exact_target,"catalogue",return_value=cat),patch.object(exact_target.freshness,"recent",return_value={}),patch.object(exact_target,"local_eligible",return_value=True),patch.object(exact_target,"identity",side_effect=lambda q:q["id"]),patch.object(exact_target,"ordinary_source",return_value=True),patch.object(ready,"directory") as ordinary,patch.object(exact_target,"directory") as value_dir,patch.object(exact_target.competition,"observe",side_effect=probe):
            ordinary.return_value.glob.return_value=[Path(g+".status") for g in ids]
            value_dir.return_value.glob.return_value=[]
            for step in range(4):
                now=self.now+step*1801
                self.assertIsNone(exact_target.choose(dict(snap,observed=now),mem,now))
            self.assertEqual(observed,ids)
            self.assertEqual(len(mem["exact_unit_probed"]),20)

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

    def test_diagonal_exact_source_requires_replayed_identification(self):
        from missions.pnp.lbcert import value_audit
        _,_,_,emit7=value_audit.engines()
        t=7088620984592498106702533908265664511
        f={'table': 8786469611110399, 'n': 6, 'lower': 12, 'upper': 12, 'source': 'lean/PEqualNP/Outside/V_meta_77541__k12.lean', 'blob': 'dc2313a1011f7104e10059a344ddcc27ecda01a4', 'kind': 'exact', 'bytes': 244632}
        w=[[['and', [1, 3]], ['or', [5, 7]], ['and', [0, 8]], ['and', [6, 9]], ['and', [0, 1]], ['and', [3, 5]], ['or', [11, 12]], ['and', [2, 13]], ['or', [10, 14]], ['or', [4, 7]], ['and', [15, 16]], ['not', [17]]], 18]
        stmt=f"PEqualNP.MetaComplexity.HasCircuitSize 7 (fun x : Fin 7 → Bool => ({t} : ℕ).testBit (PEqualNP.MetaComplexity.tableIndex x))"
        p=dict(self.packet,template=stmt+" @@VALUE@@ ∧ ∀ t : ℕ, "+stmt+" t → @@VALUE@@ ≤ t")
        q=dict(gid=GID,table=t,max=20,imports=p["imports"],template=p["template"],file_form=p["file_form"],value_holes=2,lower=12,upper=12,witness=w,
               chain=[dict(kind="diagonal",i=0,j=4),dict(kind="source",table=1537266235689893759,n=6,fact=f)])
        def fixture(mirror,base,fact,root):
            return "import PEqualNP.Defs\n-- Exact base "+fact["source"]+" blob "+fact["blob"]+".\nnamespace "+root+"\n"
        with patch.object(emit7,"source",side_effect=fixture),patch.object(value_audit,"source_fact",return_value=f):
            meta,raw,digest=emit7.build("fixture","a"*40,q)
            self.assertEqual(value_audit.audit(p,raw,"fixture","a"*40)[0],meta)
            with self.assertRaises(ValueError):
                value_audit.audit(p,raw+b"\n","fixture","a"*40)
            with self.assertRaises(ValueError):
                emit7.build("fixture","a"*40,dict(q,chain=[dict(kind="diagonal",i=0,j=3),q["chain"][-1]]))
            with patch.object(value_audit,"source_fact",return_value=dict(f,table=1)):
                with self.assertRaises(ValueError):value_audit.audit(p,raw,"fixture","a"*40)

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
