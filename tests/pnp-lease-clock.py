"""Offline regression for desk TTL changes, delayed replies and legacy state."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from missions.pnp import config, desk, lease_clock, reconcile, state

class Clock(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p=patch.object(config,"GAPS_DIR",self.tmp.name)
        self.p.start()
        self.addCleanup(self.p.stop)
        self.gap="L-meta-1"

    def test_long_ttl_does_not_delay_renewal(self):
        rec=lease_clock.fields(2247,1000)
        self.assertFalse(lease_clock.due(rec,1239))
        self.assertTrue(lease_clock.due(rec,1240))
        self.assertTrue(lease_clock.fresh(rec,1001,300))
        self.assertFalse(lease_clock.fresh(rec,1301,300))

    def test_short_expiry_and_legacy(self):
        self.assertTrue(lease_clock.due({"lease_expires_at":2247},1000))
        self.assertFalse(lease_clock.fresh({"lease_expires_at":2247},1000,300))
        self.assertTrue(lease_clock.due(lease_clock.fields(1200,1000),1001))
        self.assertFalse(lease_clock.fresh(lease_clock.fields(1025,1000),1001,300))
        self.assertTrue(lease_clock.due(lease_clock.fields(2247,1000),999))
        self.assertTrue(lease_clock.due({"lease_expires_at":float("inf"),"lease_beat_at":1000},1001))

    def test_parse_timezone_and_fallback(self):
        self.assertEqual(lease_clock.parse_expiry({"expires_at":"1970-01-01T00:37:27Z"}),2247)
        self.assertIsNone(lease_clock.parse_expiry({"expires_at":"1970-01-01T00:37:27"}))
        self.assertIsNone(lease_clock.parse_expiry("legacy-lease"))
        self.assertEqual(lease_clock.fields(None,1000)["lease_expires_at"],1600)
        self.assertEqual(lease_clock.fields(999,1000)["lease_expires_at"],999)

    def test_desk_beat_uses_exact_expiry(self):
        d=desk.Desk(request=lambda *args:(200,'{"lease":{"expires_at":"1970-01-01T00:37:27Z"}}'),min_interval=0)
        self.assertEqual(d.beat("fixture"),200)
        self.assertEqual(d.last_expires_at,2247)

    def test_reconcile_and_stale_reply(self):
        state.create(self.gap,state="LEASED",lease="one",**lease_clock.fields(2247,1000))
        class Desk:
            last_expires_at=2487
            calls=0
            def beat(self,lease):
                self.calls+=1
                return 200
        d=Desk()
        with patch.object(reconcile.time,"time",return_value=1239):
            reconcile._heartbeat(self.gap,state.load(self.gap),d)
        self.assertEqual(d.calls,0)
        with patch.object(reconcile.time,"time",return_value=1240):
            reconcile._heartbeat(self.gap,state.load(self.gap),d)
        self.assertEqual(d.calls,1)
        self.assertEqual(state.load(self.gap)["lease_beat_at"],1240)
        self.assertEqual(state.load(self.gap)["lease_expires_at"],2487)
        self.assertTrue(state.record_lease_renewal(self.gap,"one",2247,1000))
        self.assertEqual(state.load(self.gap)["lease_beat_at"],1240)
        state.transition(self.gap,"STALE")
        state.reacquire(self.gap,lease="two",lease_expires_at=2500)
        self.assertIsNone(state.load(self.gap)["lease_beat_at"])
        self.assertFalse(state.record_lease_renewal(self.gap,"one",9999,1300))
        self.assertEqual(state.load(self.gap)["lease_expires_at"],2500)

if __name__=="__main__":
    unittest.main()
