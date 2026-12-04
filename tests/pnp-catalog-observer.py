import fcntl
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp import config, observation
from missions.pnp.lbcert import live, catalog_observer


class Observer(unittest.TestCase):
    def test_baseline_fresh_and_outage(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(config, "STATE_ROOT", tmp), patch.object(observation.ledger, "mark") as mark:
            def observe(at, ids, complete=True):
                observation.record({"observed": at, "complete": complete, "gaps": dict.fromkeys(ids)}, now=at)
            observe(100, ["a"])
            mark.assert_not_called()
            observe(110, ["a", "b"])
            mark.assert_called_once_with("seen", "b")
            mark.reset_mock()
            observe(115, ["c"], False)
            observe(400, ["a", "d"])
            mark.assert_not_called()
            observe(410, ["a", "d", "e"])
            mark.assert_called_once_with("seen", "e")
            observe(405, ["f"])
            mark.assert_called_once_with("seen", "e")

    def test_explicit_release_from_partial_catalog(self):
        from datetime import datetime,timezone
        def stamp(t):return datetime.fromtimestamp(t,timezone.utc).isoformat()
        def row(gid,posted,**kw):
            return dict(id=gid,posted_at=stamp(posted),offerable_now=True,
                        pr_open=0,statement="True",**kw)
        rows=[row("L-meta-1",950),row("L-meta-2",600),
              row("L-meta-3",950),row("L-meta-3",950),row("L-meta-4",1001)]
        rows[0]["kind"]="prove"
        rows.append(dict(row("L-meta-5",950),pr_open=1))
        rows.append(dict(row("L-meta-6",950),statement=None))
        rows.append(dict(row("L-meta-7",950),posted_at="1970-01-01"))
        rows.append(dict(row("L-meta-8",950),offerable_now=False))
        doc={"updated_at":stamp(990),"gaps":rows}
        with tempfile.TemporaryDirectory() as tmp, patch.object(config,"STATE_ROOT",tmp),patch.object(observation.ledger,"mark") as mark:
            observation.record_posted(doc,now=1000)
            mark.assert_called_once_with("seen","L-meta-1",source="catalog-posted-at",posted_at=950)
            observation.record_posted(doc,now=1010)
            self.assertEqual(mark.call_count,1)
            observation.record({"complete":True,"observed":1015,"gaps":{"L-meta-1":{}}},now=1015)
            self.assertEqual(mark.call_count,1)
            self.assertEqual(observation.posted_arrivals(doc,now=1400),[])

    def test_fresh_value_packets(self):
        from datetime import datetime, timezone
        from missions.pnp import value
        def stamp(t):
            return datetime.fromtimestamp(t, timezone.utc).isoformat()
        def row(n, **kw):
            gid = f"L-meta-{n}"
            return dict(dict(id=gid, kind="value", posted_at=stamp(950),
                             offerable_now=True, held_now=False, pr_open=0,
                             template="( @@VALUE@@ : Nat) = @@VALUE@@",
                             value_holes=2, value_max=20, imports=["PEqualNP.Defs"],
                             file_form=value.file_for(gid, "<k>")), **kw)
        rows = [row(1), row(2, value_holes=1), row(3, file_form="wrong"),
                row(4, posted_at=stamp(600)), row(5, pr_open=1),
                row(6, held_now=True), row(7), row(7),
                row(8, posted_at=stamp(1001)), row(9, template=None, statement="True"),
                row(10, offerable_now=False), row(11, held_now=None),
                row(12, template="by decide @@VALUE@@", value_holes=1)]
        doc = {"updated_at": stamp(990), "gaps": rows}
        self.assertEqual(observation.posted_arrivals(doc, 1000), [("L-meta-1", 950)])
        with tempfile.TemporaryDirectory() as tmp, patch.object(config, "STATE_ROOT", tmp), patch.object(observation.ledger, "mark") as mark:
            observation.record_posted(doc, now=1000)
            mark.assert_called_once_with("seen", "L-meta-1", source="catalog-posted-at", posted_at=950)
            observation.record_posted(doc, now=1010)
            self.assertEqual(mark.call_count, 1)
        self.assertEqual(observation.posted_arrivals(doc, 1251), [])

    def test_posted_time_not_http_refresh_time(self):
        from missions.pnp import freshness
        events=[dict(stage="seen",gid="L-meta-1",t=990,
                     source="catalog-posted-at",posted_at=710),
                dict(stage="seen",gid="L-meta-2",t=990)]
        with patch.object(freshness.ledger,"read",return_value=events):
            self.assertEqual(freshness.recent(1000),{"L-meta-1":710,"L-meta-2":990})
            self.assertEqual(freshness.recent(1011),{"L-meta-2":990})

    def test_shared_fresh_cache(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(live, "GAPS_CACHE", os.path.join(tmp, "catalog.json")), patch.object(live.time, "time", return_value=100), patch.object(live, "_fetch_gaps") as fetch:
            with open(live.GAPS_CACHE, "wb") as f:
                f.write(b'{"gaps":[]}')
            with open(live.GAPS_CACHE + ".meta", "w") as f:
                json.dump({"at": 95}, f)
            self.assertEqual(live.gaps_bytes(), b'{"gaps":[]}')
            fetch.assert_not_called()

    def test_contention_uses_old_cache_without_refresh(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(live, "GAPS_CACHE", os.path.join(tmp, "catalog.json")), patch.object(live.time, "time", return_value=100), patch.object(live, "_fetch_gaps") as fetch:
            with open(live.GAPS_CACHE, "wb") as f:
                f.write(b'{"gaps":[]}')
            with open(live.GAPS_CACHE + ".meta", "w") as f:
                json.dump({"at": 50}, f)
            with open(live.GAPS_CACHE + ".lock", "a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.assertEqual(live.gaps_bytes(), b'{"gaps":[]}')
                fetch.assert_not_called()
                with open(live.GAPS_CACHE + ".meta") as f:
                    self.assertEqual(json.load(f)["at"], 50)

    def test_catalog_independent_of_status_error(self):
        with patch.object(catalog_observer.frontier, "refresh", side_effect=OSError), patch.object(live, "gaps_bytes") as gaps:
            with self.assertRaises(OSError):
                catalog_observer.refresh()
            gaps.assert_called_once_with(timeout=20)


if __name__ == "__main__":
    unittest.main()
