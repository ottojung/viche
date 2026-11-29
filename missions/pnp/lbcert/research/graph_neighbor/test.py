"""Regression tests for the offline experiment, no leases or compilation of Lean."""
import json
from pathlib import Path
import tempfile
import unittest
from run import evaluate, truth, run, transport
from boundary import boundary, compact
from muxsat import solve

def seed(gates):
    return {"id":"fixture","commit":"fixture","blob":"fixture","gates":gates}

class GraphNeighborTests(unittest.TestCase):
    def run_search(self,edges,gates,depth):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"out.json"
            run([{"id":"target","edges":edges}],[seed(gates)],out,depth,10)
            return json.loads(out.read_text())

    def test_boundary_exactness(self):
        edges=[(0,1),(0,2),(3,4)]
        t=truth(edges); rows=boundary(edges)
        self.assertTrue(all(any((r&s)==s and t>>s&1 for s in rows) for r in range(256) if t>>r&1))
        self.assertTrue(all(any((r&s)==r and not t>>s&1 for s in rows) for r in range(256) if not t>>r&1))

    def test_compaction(self):
        g=compact([("and",[0,1]),("and",[1,0]),("or",[8,9]),("or",[3,4])],10)
        self.assertEqual(g,[(0,1,0)])
        self.assertEqual(evaluate(g),truth([(0,1)]))

    def test_sat(self):
        status,g=solve([(0,1),(0,2)],2,3)
        self.assertTrue(status)
        self.assertEqual(evaluate(g),truth([(0,1),(0,2)]))
        self.assertEqual(solve([(0,1),(0,2)],1,3),(False,None))

    def test_transport(self):
        self.assertEqual(evaluate(transport([(5,6,0)],sum(i<<(3*j) for j,i in enumerate([5,6,0,1,2,3,4,7])))),truth([(0,1)]))

    def test_exact_relabeling(self):
        rows=self.run_search([(4,7)],[(0,1,0)],0)
        self.assertEqual(len(rows),1)
        self.assertEqual(evaluate(rows[0]["gates"]),truth([(4,7)]))

    def test_one_edit(self):
        rows=self.run_search([(0,1),(0,2)],[(1,2,0),(0,8,0)],1)
        self.assertEqual(len(rows),1)
        self.assertEqual(evaluate(rows[0]["gates"]),truth([(0,1),(0,2)]))

    def test_twohot_false_positive(self):
        # x0*x1 + x2*x3*x4 agrees on all 28 two-hot rows but not all 256.
        self.assertEqual(self.run_search([(0,1)],[(0,1,0),(2,3,0),(9,4,0),(8,10,1)],0),[])

if __name__=="__main__":unittest.main()
