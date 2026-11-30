"""Regression for outcome-driven alerts without a new service or mutation."""
from datetime import datetime, timezone
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp import drought as d

NOW=10000

def e(t,stage,**kw):
    return dict(t=t,stage=stage,**kw)

def sample(t,p):
    return dict(source_checked_at=datetime.fromtimestamp(t,timezone.utc).isoformat(),
                available=True,score_metric="points",our_points=p)

class Tests(unittest.TestCase):
    def run_case(self,*events,points=5):
        return d.assess([e(5000,"seen"),*events],[sample(5000,5)],sample(9999,points),NOW)
    def test_generation_drought(self):
        r=self.run_case(e(9900,"posting_generated",result="unsupported"))
        self.assertEqual(r["alert"],"generation_drought")
        self.assertEqual(r["points_delta"],0)
        self.assertIsNone(r["last_pr_age_seconds"])
    def test_generated_no_pr(self):
        r=self.run_case(e(9900,"posting_generated",result="generated"))
        self.assertEqual(r["alert"],"generated_without_pr")
    def test_credit_lag_not_restart_alert(self):
        r=self.run_case(e(9900,"pr_opened"))
        self.assertEqual(r["category"],"credit_lag")
        self.assertIsNone(r["alert"])
    def test_progress(self):
        self.assertEqual(self.run_case(e(9900,"pr_opened"),points=6)["category"],"publication_active")
    def test_unknown_stale(self):
        self.assertEqual(self.run_case()["category"],"unknown")
        r=d.assess([e(9999,"seen")],[],{},NOW)
        self.assertIsNone(r["no_pr_for_window"])
        self.assertIsNone(r["alert"])
    def test_no_activity(self):
        self.assertEqual(self.run_case(e(9999,"seen"))["alert"],"no_posting_activity")
    def test_tail_truncation(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"x"
            p.write_text('{"t":1}\n'+('x'*30)+'\n{"t":2}\n')
            self.assertEqual(d.read_tail(p,20),[{"t":2}])
    def test_future_event_not_accepted(self):
        r=self.run_case(e(10001,"pr_opened"))
        self.assertEqual(r["category"],"unknown")
    def test_missing_points_not_zero(self):
        r=d.assess([e(5000,"seen"),e(9999,"pr_opened")],[],{},NOW)
        self.assertIsNone(r["points_delta"])
        self.assertFalse(r["leaderboard_fresh"])

if __name__=="__main__":
    unittest.main()
