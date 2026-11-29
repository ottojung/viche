import unittest
import random
from search import evaluate,optimize,matrix_inputs
from cover import build,pair,optimize as optimize_cover

class SearchTests(unittest.TestCase):
    def test_rebuild(self):
        hits=[]
        g,o,_,_=optimize([12,10],[(0,0,1),(1,2,2),(0,0,0)],3,15,.05,on_hit=lambda *x:hits.append(x))
        self.assertEqual(evaluate([12,10],g)[o],8)
        self.assertEqual(len(g),1)
        self.assertTrue(hits)
    def test_bad_gate(self):
        with self.assertRaises(ValueError):evaluate([1],[(0,0,1)])
    def test_pair(self):
        r=[(1,2),(2,1)];g,o=build(2,r,[(0,1)],random.Random(1))
        self.assertEqual(evaluate(matrix_inputs(2),g)[o],6)
    def test_cover(self):
        r=[(1,1)];g,o=build(2,r,pair(r,random.Random(1)),random.Random(2))
        self.assertEqual(optimize_cover([1,0],r,g,o,.02,1,lambda *x:None)[0],1)
        with self.assertRaises(ValueError):optimize_cover([1,0],[(1,3)],g,o,.02,1,lambda *x:None)
if __name__=='__main__':unittest.main()
