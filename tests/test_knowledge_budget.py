import importlib.util
import json
import multiprocessing
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "government/knowledge-budget.py"
spec = importlib.util.spec_from_file_location("budget", SOURCE)
budget = importlib.util.module_from_spec(spec)
spec.loader.exec_module(budget)

LIMIT = {"tokens": 20, "cpu_seconds": 20, "wall_seconds": 20}
CLAIM = {"tokens": 10, "cpu_seconds": 10, "wall_seconds": 10}


def worker(args):
    try:
        budget.reserve(*args)
        return True
    except ValueError:
        return False


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.cfg = root / "config.json"
        self.db = root / "budget.sqlite3"
        self.data = {
            "schema": "viche-knowledge-budget-v1",
            "expires_at": 4102444800,
            "aggregate": LIMIT.copy(),
            "offices": {name: {"limit": LIMIT.copy(), "per_dispatch": CLAIM.copy()} for name in budget.OFFICES},
        }
        self.save()

    def save(self):
        self.cfg.write_text(json.dumps(self.data))

    def reserve(self, office="statistics", key="one"):
        budget.reserve(self.cfg, self.db, office, key)

    def test_exhaustion_and_no_replay(self):
        self.reserve()
        self.reserve(key="two")
        with self.assertRaises(ValueError):
            self.reserve(key="three")
        with self.assertRaises(ValueError):
            self.reserve(key="one")

    def test_aggregate_across_offices(self):
        self.reserve()
        self.reserve("foresight", "two")
        with self.assertRaises(ValueError):
            self.reserve("strategy", "three")

    def test_missing_and_expired_fail_closed(self):
        self.data["expires_at"] = 1
        self.save()
        with self.assertRaises(ValueError):
            self.reserve()
        self.data["expires_at"] = 4102444800
        del self.data["offices"]["spying"]
        self.save()
        with self.assertRaises(ValueError):
            self.reserve()

    def test_concurrent_reservations(self):
        args = [(self.cfg, self.db, "statistics", str(i)) for i in range(12)]
        with multiprocessing.Pool(6) as pool:
            outcomes = pool.map(worker, args)
        self.assertEqual(sum(outcomes), 2)


if __name__ == "__main__":
    unittest.main()
