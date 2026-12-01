"""Unchecked plugin cache is not equivalent to checked proof stock."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp.lbcert import cache_policy as c

class Tests(unittest.TestCase):
    def setUp(self):
        self.routes=[("alpha","v1"),("beta","v2")]
        for p in [patch.object(c.plugins,"families_of",return_value=self.routes),
                  patch.object(c.ready,"verified",return_value=None)]:
            p.start();self.addCleanup(p.stop)
        self.data=b"proof"
        self.marker=c.success_marker("generated",self.routes,"beta",self.data)

    def test_actual_fallback_and_digest(self):
        self.assertTrue(c.eligible("L-meta-1",self.marker,"goal",self.data))
        self.assertFalse(c.eligible("L-meta-1",self.marker,"goal",b"other"))
        self.assertFalse(c.eligible("L-meta-1",self.marker.replace("provider_version=v2","provider_version=old"),"goal",self.data))
        self.assertFalse(c.eligible("L-meta-1",self.marker.replace("provider=beta","provider=unknown"),"goal",self.data))

    def test_route_changed(self):
        with patch.object(c.plugins,"families_of",return_value=[("alpha","v1"),("beta","v3")]):
            self.assertFalse(c.eligible("L-meta-1",self.marker,"goal",self.data))

    def test_quarantined_provider_and_legacy(self):
        routes=[("alpha","v1"),("nonmono6","v2")]
        marker=c.success_marker("generated",routes,"nonmono6",self.data)
        with patch.object(c.plugins,"families_of",return_value=routes):
            self.assertFalse(c.eligible("L-meta-1",marker,"goal",self.data))
        for status in ["generated plugin nonmono6 v1","generated plugin alpha v1","", "failed plugin alpha v1"]:
            self.assertFalse(c.eligible("L-meta-1",status,"goal",self.data))

    def test_exact_receipt_survives_old_provider(self):
        with patch.object(c.ready,"verified",return_value={"digest":hashlib.sha256(self.data).hexdigest()}):
            self.assertTrue(c.eligible("L-meta-1","generated plugin nonmono6 old","goal",self.data))
            self.assertFalse(c.eligible("L-meta-1","generated plugin nonmono6 old","goal",b"other"))
            self.assertFalse(c.needs_regeneration("L-meta-1","generated plugin nonmono6 old","new"))

    def test_regeneration_of_old_or_changed_stock(self):
        v=c.plugins.route_identity(self.routes)[1]
        self.assertTrue(c.needs_regeneration("L-meta-1","generated plugin alpha old",v))
        self.assertTrue(c.needs_regeneration("L-meta-1",self.marker,"new"))
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"proof.lean"
            self.assertTrue(c.needs_regeneration("L-meta-1",self.marker,v,p))
            p.write_bytes(self.data)
            self.assertFalse(c.needs_regeneration("L-meta-1",self.marker,v,p))
            p.write_bytes(b"changed")
            self.assertTrue(c.needs_regeneration("L-meta-1",self.marker,v,p))

    def test_nonplugin_stock_unchanged(self):
        self.assertTrue(c.eligible("L-meta-1","generated lb_cert","goal",self.data))

if __name__=="__main__":unittest.main()
