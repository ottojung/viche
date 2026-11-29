"""Offline regression: full truth-table replay and permutation transfer."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"missions/pnp/lbcert/research/compression"))
from graph_extract import evaluate, target, compact
from graph_neighbor import run

class Test(unittest.TestCase):
    def test_compact(self):
        gates=[(0,4,5),(1,1,2),(0,0,9)]
        self.assertEqual(compact(gates,10),[(1,1,2),(0,0,8)])
        self.assertEqual(evaluate(gates,10),target([(0,1),(0,2)]))
        with self.assertRaises(ValueError):
            evaluate([(0,8,0)],8)

    def test_transfer(self):
        seed={"id":"synthetic","commit":"fixture","blob":"fixture",
              "edges":[[0,1],[0,2]],"gates":[[1,1,2],[0,0,8]]}
        es=[[0,3],[0,7]]
        base=[(0,0,3),(0,0,7),(1,8,9)]
        row=["test",3,3,0,0,es,base]
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"out.json"
            corpus={"revision":"fixture","rows":[seed]}
            run(corpus,[row],out,2)
            hit=json.loads(out.read_text())["improvements"][0]
            self.assertEqual(len(hit["gates"]),2)
            self.assertEqual(evaluate(hit["gates"],9),target(es))
            bad=dict(seed,gates=[[1,1,2],[1,0,8]])
            with self.assertRaises(ValueError):
                run({"revision":"fixture","rows":[bad]},[row],out,2)

if __name__=="__main__":
    unittest.main()
