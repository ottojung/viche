"""Offline regression for closed historical PRs and stale cache replay."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch, Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp import config, state, posting, jobs, publish, reconcile, github, publication_history, fastlane, support

GID="L-meta-582"
SHA="a"*40
OLD="b"*40
PATH="lean/PEqualNP/Outside/L_meta_582.lean"
MODULE="PEqualNP.Outside.L_meta_582"
DATA=f"import Mathlib\ntheorem {MODULE} : 1 + 1 = 2 := by\n  norm_num\n".encode()
DIGEST=hashlib.sha256(DATA).hexdigest()
PR=123

class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        p=patch.multiple(config,STATE_ROOT=t.name,GAPS_DIR=t.name+"/gaps",CACHE_DIR=t.name+"/cache")
        p.start();self.addCleanup(p.stop)
    def make(self,status="LEASED",history=True,**kw):
        r=dict(state=status,statement="1 + 1 = 2",module=MODULE,path=PATH,imports=[],
               lease="new-lease",lease_obtained_at=time.time()-1200,
               lease_expires_at=time.time()+600,work_lane="posting")
        rec=state.create(GID,**(r|kw))
        if history:state.event(GID,"published",{"pr":PR,"sha":OLD,"digest":DIGEST})
        return rec
    def prior(self,**kw):
        return dict(author_id=config.CONTRIBUTOR_ID,head_repo_id=config.FORK_ID,
                    base_repo_id=config.UPSTREAM_ID,base_ref=config.BASE_REF,
                    head_ref=config.branch_for(GID),title=GID,head_sha=OLD,
                    state="closed",merged=False)|kw
    def test_history_exact_and_same_pr_correction(self):
        rec=self.make()
        state.event(GID,"published",{"pr":3,"sha":"invalid","digest":DIGEST})
        self.assertEqual(publication_history.published(GID),[dict(pr=PR,sha=OLD,digest=DIGEST)])
        self.assertTrue(publication_history.replayed(rec,DATA))
        self.assertFalse(publication_history.replayed(rec,DATA+b"\n"))
        self.assertFalse(publication_history.replayed(rec|{"pr_number":PR},DATA))
    def test_jobs_fences_both_old_and_new_bytes(self):
        self.make()
        f=self.root/"candidate.lean";f.write_bytes(DATA)
        with patch.object(jobs,"launch") as launch:
            for data in (DATA,DATA+b"\n"):
                f.write_bytes(data)
                with self.assertRaisesRegex(publish.StopPublish,"previously published|historical PR"):
                    jobs.submit(GID,str(f))
            launch.assert_not_called()
        self.assertEqual(state.load(GID)["state"],"LEASED")
    def test_posting_skips_history_before_any_generator(self):
        r=self.make()
        with patch.object(posting,"paused",return_value=False),patch.object(posting.ready,"competition",return_value={}),patch.object(posting,"generate") as gen:
            posting.run(GID,support.attempt(r))
            gen.assert_not_called()
        self.assertEqual(state.load(GID)["posting"]["result"],"unknown")
        self.assertIsNone(fastlane.cand_ready(GID))
    def test_pr_validation_stops_before_impossible_sha_query(self):
        with patch.object(github,"get_pr",return_value=self.prior()),patch.object(github,"commit_verification") as verify,patch.object(github,"pr_files") as files,patch.object(github,"pr_commits") as commits:
            _,problems=github.validate_created(PR,SHA,PATH)
            self.assertIn("PR head SHA differs from the signed revision",problems)
            verify.assert_not_called();files.assert_not_called();commits.assert_not_called()
    def fault(self,expiry,**kw):
        return self.make("FAULT",commit_sha=SHA,branch=config.branch_for(GID),candidate_digest=DIGEST,
                  lease_expires_at=expiry,**kw)
    def test_expired_identical_conflict_retired_once(self):
        self.fault(time.time()-1)
        gh=Mock();gh.pr_exists_for.return_value=PR
        gh.validate_created.return_value=self.prior(),["head mismatch"]
        git=Mock();git.remote_branch_sha.return_value=OLD
        desk=Mock()
        r=reconcile.reconcile_gap(GID,desk=desk,gh=gh,git=git)
        self.assertEqual(r["state"],"RELEASED")
        self.assertEqual(state.load(GID)["retired_publication"]["pr"],PR)
        self.assertEqual(state.load(GID)["commit_sha"],SHA)
        self.assertEqual(reconcile.reconcile_gap(GID,desk=desk,gh=gh,git=git)["result"],"terminal")
        gh.validate_created.assert_called_once()
        desk.release.assert_not_called();git.push_branch.assert_not_called()
    def test_not_retired_when_any_identity_or_branch_condition_fails(self):
        for pr,remote,expiry in [(self.prior(state="open"),OLD,-1),(self.prior(merged=True),OLD,-1),
                                 (self.prior(author_id=999),OLD,-1),(self.prior(),SHA,-1),
                                 (self.prior(),OLD,600)]:
            with self.subTest(pr=pr,remote=remote,expiry=expiry):
                if state.load(GID):
                    Path(state.state_path(GID)).unlink();Path(state.events_path(GID)).unlink()
                self.fault(time.time()+expiry)
                gh=Mock();gh.pr_exists_for.return_value=PR
                gh.validate_created.return_value=pr,["head mismatch"]
                git=Mock();git.remote_branch_sha.return_value=remote
                desk=Mock()
                self.assertFalse(reconcile.recover_fault(GID,state.load(GID),desk,gh,git))
                self.assertEqual(state.load(GID)["state"],"FAULT")
                desk.release.assert_not_called()

if __name__=="__main__":unittest.main()
