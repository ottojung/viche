"""Prepared source is versioned, but a checked receipt is independent."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp import config, exact_target, fastlane, posting
from missions.pnp.lbcert import prepared, ready, plugins, autosolve

GID="L-meta-42"
NAME="fixture"
SHA="0123456789ab"
STATEMENT="True"

class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.cands=self.root/"lbcert"/"cands"
        self.cands.mkdir(parents=True)
        self.source=self.cands/(GID+".lean")
        self.source.write_bytes(b"proof")
        self.marker=self.cands/(GID+".status")
        self.rec=dict(gap_id=GID,statement=STATEMENT,module="M",path="M.lean",imports=[])
        self.q=dict(id=GID,statement=STATEMENT,module="M",file="M.lean",imports=[])
        for obj,kw in [(config,dict(STATE_ROOT=tmp.name)),(fastlane,dict(CANDS=str(self.cands))),
                       (autosolve,dict(CANDS=str(self.cands)))]:
            p=patch.multiple(obj,**kw);p.start();self.addCleanup(p.stop)
        p=patch.object(plugins,"family_of",return_value=(NAME,SHA));p.start();self.addCleanup(p.stop)
        p=patch.object(plugins,"quarantined",side_effect=lambda name:name=="bad");p.start();self.addCleanup(p.stop)
        p=patch.object(fastlane.state,"load",return_value=self.rec);p.start();self.addCleanup(p.stop)
        p=patch("missions.pnp.publication_history.published",return_value=False);p.start();self.addCleanup(p.stop)
        p=patch.object(posting.validate,"validate");p.start();self.addCleanup(p.stop)

    def test_consumer_fence(self):
        for marker,accepted in [
            (f"generated plugin {NAME} {SHA}",True),
            (f"ok plugin {NAME} {SHA}",True),
            (f"generated plugin {NAME} {'0'*12}",False),
            (f"generated plugin other {SHA}",False),
            (f"generated plugin bad {SHA}",False),
            ("generated plugin fixture",False),
            ("unsupported",False),
            ("generated",True),
        ]:
            with self.subTest(marker=marker):
                self.marker.write_text(marker)
                self.assertEqual(exact_target.ordinary_source(self.q),accepted)
                self.assertEqual(bool(fastlane.cand_ready(GID)),accepted)
                self.assertEqual(bool(posting.cached_candidate(self.rec)),accepted)

    def test_checked_receipt_not_regenerated(self):
        self.marker.write_text(f"ok plugin {NAME} {'0'*12}")
        with patch.object(ready,"verified",return_value={"digest":"verified"}):
            self.assertEqual(fastlane.cand_ready(GID),str(self.source))
            self.assertFalse(autosolve.fresh(GID,SHA))

    def test_old_unverified_version_retries(self):
        self.marker.write_text(f"generated plugin {NAME} {'0'*12}")
        self.assertTrue(autosolve.fresh(GID,SHA))
        self.marker.write_text(f"generated plugin {NAME} {SHA}")
        self.assertFalse(autosolve.fresh(GID,SHA))
        self.assertFalse(prepared.current(self.marker.read_text().split(),None))
        self.assertFalse(prepared.current(self.marker.read_text().split(),STATEMENT,False))

if __name__=="__main__":unittest.main()
