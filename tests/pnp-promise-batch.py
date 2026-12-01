import json
"""Offline tests for version-bound staging and exact receipt admission."""
import sys,tempfile,time,hashlib,unittest,io,contextlib,json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp.lbcert.generators.promise import batch as b
from missions.pnp import config, allocator
from missions.pnp.lbcert import ready

GID="L-meta-24806"
MODULE="PEqualNP.Outside.L_meta_24806"
STATEMENT=("∃ C : PEqualNP.CircuitLowerBounds.Circuit, PEqualNP.MetaComplexity.FanInTwo C ∧ C.size ≤ 9 ∧ "
           "∀ i j : Fin 6, C.eval (List.ofFn fun k : Fin 6 => decide (k = i ∨ k = j)) = "
           "(2 : ℕ).testBit (6 * min i.val j.val + max i.val j.val)")
Q={"id":GID,"module":MODULE,"statement":STATEMENT,"file":"lean/PEqualNP/Outside/L_meta_24806.lean","imports":["PEqualNP.Defs"],"pr_open":0}

class Tests(unittest.TestCase):
    def test_stop_blocks_verification(self):
        with tempfile.TemporaryDirectory() as d,patch.object(config,"STATE_ROOT",d):
            b.root().mkdir();(b.root()/"STOP").touch()
            with patch.object(b.checklocal,"check") as check:
                self.assertEqual(b.verify(Q,"fixture"),("transient","generator paused"))
                check.assert_not_called()

    def test_versioned_attempts_and_fallback(self):
        with tempfile.TemporaryDirectory() as d,patch.object(config,"STATE_ROOT",d),patch.object(config,"GAPS_DIR",d+"/gaps"):
            b.root().mkdir()
            db=b.database(b.root()/"promise-batch.sqlite")
            v=b.version();k=b.key(Q,v)
            self.assertTrue(b.claimed(Q,set()))
            b.put(db,k,"refused")
            self.assertFalse(b.claimed(Q,b.fallback_keys()))
            self.assertIsNone(b.get(db,b.key(Q,v+"changed")))
            b.put(db,k,"staged","candidate",4)
            self.assertEqual(b.get(db,k)["source"],"candidate")
            self.assertTrue(b.claimed(Q,b.fallback_keys()))
            self.assertEqual(b.batch_status()["attempts"],{"staged":1})
            with patch.object(sys,"argv",["batch","--status"]),contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(b.main(),0)
                self.assertEqual(json.loads(output.getvalue())["attempts"],{"staged":1})
            db.close()
    def test_staged_cache_exact_only_and_never_a_checked_receipt(self):
        from missions.pnp import posting
        from missions.pnp.lbcert import plugins
        with tempfile.TemporaryDirectory() as d,patch.object(config,"STATE_ROOT",d):
            b.root().mkdir()
            db=b.database(b.root()/"promise-batch.sqlite")
            rec={"gap_id":GID,"path":Q["file"],"module":MODULE,"statement":STATEMENT,
                 "imports":Q["imports"]}
            src,gates,_=b.candidate(Q,b.gen.parse(STATEMENT))
            k=b.key(Q,b.version())
            b.put(db,k,"staged",src,gates)
            self.assertEqual(b.staged_candidate(rec),src.encode())
            self.assertIsNone(b.staged_candidate({**rec,"statement":STATEMENT+" "}))
            self.assertIsNone(b.staged_candidate({**rec,"module":MODULE+"wrong"}))
            with patch.object(plugins,"run",side_effect=AssertionError("cache miss")):
                status,out=posting.generate(rec,Path(d))
                self.assertEqual(status,"generated")
                self.assertEqual(out.read_bytes(),src.encode())
            self.assertIsNone(ready.verified(GID))
            b.put(db,k,"invalid",src,gates)
            self.assertIsNone(b.staged_candidate(rec))
            b.put(db,k,"staged","bad source",gates)
            self.assertIsNone(b.staged_candidate(rec))
            db.close()

    def test_maintenance_blocks_verification(self):
        with tempfile.TemporaryDirectory() as d,patch.object(config,"STATE_ROOT",d):
            b.root().mkdir()
            now=time.time()
            (b.root()/"MAINTENANCE.json").write_text(json.dumps(
                {"at":now,"expires":now+60,"reason":"test","author":"operator"}))
            with patch.object(b.checklocal,"check") as check:
                self.assertEqual(b.verify(Q,"fixture"),("transient","generator paused"))
                check.assert_not_called()

    def test_current_competition_and_exact_lease(self):
        row={"held":1,"parallel":1}
        self.assertFalse(b.eligible(Q,row,None))
        self.assertTrue(b.eligible(Q,{"held":0,"parallel":1},None))
        self.assertFalse(b.eligible({**Q,"pr_open":1},{"held":0,"parallel":1},None))
        rec={"state":"LEASED","statement":STATEMENT,"lease":"fixture","lease_expires_at":time.time()+1000}
        self.assertTrue(b.eligible(Q,row,rec))
        self.assertFalse(b.eligible(Q,row,{**rec,"statement":"changed"}))
        self.assertFalse(b.eligible(Q,row,{**rec,"candidate_digest":"busy"}))
    def test_offerable_priority_does_not_confuse_open_slot_with_offer(self):
        p=b.gen.parse(STATEMENT)
        row={"held":0,"parallel":1,"level":"solid","points":50}
        fresh={GID:time.time()}
        speculative=b.priority({**Q,"offerable_now":False},p,row,None,fresh)
        unknown=b.priority(Q,p,row,None,fresh)
        actual=b.priority({**Q,"offerable_now":True},p,row,None,{})
        self.assertLess(actual,speculative)
        self.assertEqual(speculative,unknown)
        held={"state":"LEASED","statement":STATEMENT,"lease":"fixture",
              "lease_expires_at":time.time()+1000}
        self.assertLess(b.priority(Q,p,row,held,{}),actual)

    def test_candidate_semantics_and_receipt(self):
        p=b.gen.parse(STATEMENT);source,gates,_=b.candidate(Q,p)
        self.assertTrue(source);self.assertLessEqual(gates,9)
        with tempfile.TemporaryDirectory() as d,patch.object(config,"STATE_ROOT",d),patch.object(config,"GAPS_DIR",d+"/gaps"):
            b.root().mkdir()
            # The obsolete guard reads the live desk snapshot via a module-level
            # cache path; isolate it so this test exercises only receipt admission.
            with patch.object(b.live,"snapshot",return_value=None),patch.object(b.checklocal,"check",return_value=(0,{"status":"ok","sha256":"bad","checked_base":"a"*40})):
                self.assertEqual(b.verify(Q,source)[0],"transient")
                self.assertIsNone(ready.verified(GID))
                self.assertFalse((ready.directory()/(GID+".lean")).exists())
            receipt={"status":"ok","sha256":hashlib.sha256(source.encode()).hexdigest(),"checked_base":"a"*40,"id":"fixture"}
            with patch.object(b.live,"snapshot",return_value=None),patch.object(b.checklocal,"check",return_value=(0,receipt)),patch.object(allocator,"proof_of_now",return_value="acquired") as claim:
                self.assertEqual(b.verify(Q,source)[0],"checked")
                claim.assert_called_once_with(GID)
                self.assertEqual(ready.verified(GID)["digest"],receipt["sha256"])
    def test_shared_dag_reduces_formula_cost(self):
        from missions.pnp.lbcert.generators.promise import dag
        p=("two",6,6,9,4362044,"FanInTwo")
        witness=dag.search(p,3)
        self.assertTrue(witness)
        self.assertTrue(b.gen.valid(p,witness))
        self.assertLessEqual(len(witness[0]),9)
    def test_transient_does_not_become_checked(self):
        with tempfile.TemporaryDirectory() as d,patch.object(config,"STATE_ROOT",d),patch.object(config,"GAPS_DIR",d+"/gaps"):
            b.root().mkdir()
            source,_,_=b.candidate(Q,b.gen.parse(STATEMENT))
            with patch.object(b.live,"snapshot",return_value=None),patch.object(b.checklocal,"check",return_value=(2,{"status":"busy"})):
                self.assertEqual(b.verify(Q,source)[0],"transient")
                self.assertIsNone(ready.verified(GID))
    def test_obsolete_guard_skips_compile_for_closed_or_contested_step(self):
        """A fresh desk snapshot showing a closed step or rival PR must skip
        the scarce compile slot entirely, before any checklocal work."""
        with tempfile.TemporaryDirectory() as d,patch.object(config,"STATE_ROOT",d):
            b.root().mkdir()
            source,_,_=b.candidate(Q,b.gen.parse(STATEMENT))
            closed={"at":time.time(),"gaps":{},"complete":True}
            with patch.object(b.live,"snapshot",return_value=closed),patch.object(b.checklocal,"check") as check:
                status,reason=b.verify(Q,source)
                self.assertEqual(status,"obsolete")
                self.assertIn("closed",reason)
                check.assert_not_called()
            open_step={"at":time.time(),"gaps":{GID:{"held":0,"parallel":1}}}
            with patch.object(b.live,"snapshot",return_value=open_step),patch.object(b.ready,"competition",return_value={GID:1}),patch.object(b.checklocal,"check") as check:
                status,reason=b.verify(Q,source)
                self.assertEqual(status,"obsolete")
                self.assertIn("rival",reason)
                check.assert_not_called()
            with patch.object(b.live,"snapshot",return_value=open_step),patch.object(b.ready,"competition",return_value={GID:0}),patch.object(b.checklocal,"check",return_value=(2,{"status":"busy"})) as check:
                self.assertEqual(b.verify(Q,source)[0],"transient")
                check.assert_called_once()

    def test_current_recovers_exact_held_row_omitted_from_sample(self):
        from missions.pnp import cli
        q=dict(Q)
        rec={"gap_id":GID,"state":"LEASED","statement":q["statement"],
             "module":q["module"],"path":q["file"],"imports":q["imports"],
             "lease":"fixture","lease_expires_at":time.time()+1000,"work_lane":"research"}
        partial={"at":time.time(),"complete":False,"gaps":{}}
        for snap in (partial,None,dict(partial,issuing="paused")):
            with patch.object(b.live,"snapshot",return_value=snap),patch.object(b.live,"gaps_bytes",return_value=json.dumps({"gaps":[q]}).encode()),patch.object(cli,"held_records",return_value=[rec]),patch.object(b.state,"load",return_value=rec),patch.object(b.ready,"verified",return_value=None),patch.object(b.freshness,"recent",return_value={}):
                rows=b.current("fixture")
                self.assertEqual(len(rows),1)
                self.assertEqual(rows[0][1]["id"],GID)
            with patch.object(b.live,"snapshot",return_value=snap),patch.object(b.live,"gaps_bytes",return_value=json.dumps({"gaps":[q]}).encode()),patch.object(cli,"held_records",return_value=[]),patch.object(b.state,"load",return_value=None),patch.object(b.freshness,"recent",return_value={}):
                self.assertEqual(b.current("fixture"),[])

    def test_partial_absence_is_transient_and_exact_held_work_continues(self):
        with tempfile.TemporaryDirectory() as d,patch.object(config,"STATE_ROOT",d),patch.object(config,"GAPS_DIR",d+"/gaps"):
            b.root().mkdir()
            source,_,_=b.candidate(Q,b.gen.parse(STATEMENT))
            snap={"at":time.time(),"complete":False,"gaps":{}}
            rec={"gap_id":GID,"state":"LEASED","statement":Q["statement"],
                 "module":Q["module"],"path":Q["file"],"imports":Q["imports"],
                 "lease":"fixture","lease_expires_at":time.time()+1000}
            with patch.object(b.live,"snapshot",return_value=snap),patch.object(b.state,"load",return_value=None),patch.object(b.checklocal,"check") as check:
                status,reason=b.verify(Q,source)
                self.assertEqual(status,"transient")
                self.assertIn("unknown",reason)
                check.assert_not_called()
            with patch.object(b.live,"snapshot",return_value=snap),patch.object(b.state,"load",return_value=rec),patch.object(b.ready,"competition",return_value={}),patch.object(b.checklocal,"check",return_value=(2,{"status":"busy"})) as check:
                self.assertEqual(b.verify(Q,source)[0],"transient")
                check.assert_called_once()
            with patch.object(b.live,"snapshot",return_value=snap),patch.object(b.state,"load",return_value=dict(rec,path="wrong.lean")),patch.object(b.checklocal,"check") as check:
                self.assertEqual(b.verify(Q,source)[0],"transient")
                check.assert_not_called()

    def test_leased_step_exempt_from_held_parallel_guard(self):
        """The desk counts our own lease in held; a leased step on the exact
        statement must still reach the checker in the common parallel=1 case,
        mirroring eligible() (test_current_competition_and_exact_lease)."""
        with tempfile.TemporaryDirectory() as d,patch.object(config,"STATE_ROOT",d),patch.object(config,"GAPS_DIR",d+"/gaps"):
            b.root().mkdir()
            source,_,_=b.candidate(Q,b.gen.parse(STATEMENT))
            from missions.pnp import state
            rec={"gap_id":GID,"state":"LEASED","statement":STATEMENT,
                 "lease":"fixture","lease_expires_at":time.time()+1000}
            full={"at":time.time(),"gaps":{GID:{"held":1,"parallel":1}}}
            with patch.object(b.state,"load",return_value=rec),patch.object(b.live,"snapshot",return_value=full),patch.object(b.ready,"competition",return_value={GID:0}),patch.object(b.checklocal,"check",return_value=(2,{"status":"busy"})) as check:
                self.assertEqual(b.verify(Q,source)[0],"transient")
                check.assert_called_once()
if __name__=="__main__":unittest.main()
