import json
from pathlib import Path
import unittest
from search import audit, circuit, MAXIMAL

class PetersenTests(unittest.TestCase):
    def test_witness(self):
        w=json.loads(Path(__file__).with_name("witness22.json").read_text())
        self.assertEqual(len(w["gates"]),22)
        self.assertTrue(audit(w["gates"],w["outputs"]))
        self.assertFalse(audit(w["gates"],[w["outputs"][0]]*2))
        gates,outs=circuit([tuple(x) for x in w["left"]],[tuple(x) for x in w["right"]])
        self.assertEqual(len(gates),22)
        self.assertTrue(audit(gates,outs))
        self.assertEqual(len(MAXIMAL),15)

if __name__=="__main__":unittest.main()
