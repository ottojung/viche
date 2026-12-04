"""The residual routes can stage source, never a checked receipt."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp import config,exact_target,validate
from missions.pnp.lbcert import ready,value_audit
from missions.pnp.lbcert.research.residual5 import emit,library as five
from missions.pnp.lbcert.research.residual6 import library as six

class Tests(unittest.TestCase):
    def cases(self):
        for lib,names in [(five,{"value6","value7"}),(six,{"value7"})]:
            for f in json.loads((lib.HERE/"fixtures.json").read_text()):
                if f["cohort"] in names:
                    yield lib,f,int(f["cohort"][-1])

    def test_exact_reproduction(self):
        seen=set()
        for lib,f,n in self.cases():
            seen.add((lib.__name__,n))
            p=f["packet"]
            meta,raw,_=emit.build_value(p,n,f["witness"],lib.default())
            self.assertEqual(value_audit.audit(p,raw)[0],meta)
            with self.assertRaises((ValueError,validate.InvalidCandidate)):
                value_audit.audit(p,raw+b"\n")
            with self.assertRaises((ValueError,validate.InvalidCandidate)):
                value_audit.audit(dict(p,value_max=0),raw)
            changed=raw.replace(b"omega",b"rfl",1)
            self.assertNotEqual(changed,raw)
            with self.assertRaises((ValueError,validate.InvalidCandidate)):
                value_audit.audit(p,changed)
        self.assertEqual(len(seen),3)

    def test_stage_without_receipt(self):
        lib,f,n=next(self.cases())
        p=f["packet"]
        _,raw,_=emit.build_value(p,n,f["witness"],lib.default())
        with tempfile.TemporaryDirectory() as d,patch.object(config,"STATE_ROOT",d),patch.object(exact_target.subprocess,"run"):
            mark=exact_target.stage(p,raw,"fixture","a"*40)
            self.assertEqual(exact_target.value_source(p),(mark["binding"]["value"],raw))
            self.assertIsNone(ready.verified(p["id"]))
            self.assertFalse(ready.marker(p["id"]).exists())

if __name__=="__main__":unittest.main()
