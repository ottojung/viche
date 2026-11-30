import unittest
from factoring import synthesize, decreasing, replay
from rewrite import compact, rewrite


class Tests(unittest.TestCase):
    def test_all_nonconstant_monotone_three_input_tables(self):
        n=3;full=255
        for t in range(1,full):
            monotone=all(not(t>>x&1) or t>>(x|1<<i)&1 for x in range(8) for i in range(3))
            r=synthesize(t,n,.02,4)
            if not monotone:
                self.assertIsNone(r)
                continue
            self.assertIsNotNone(r)
            self.assertTrue(replay(t,n,*r))
            self.assertTrue(replay(full^t,n,*decreasing(full^t,n,.02,4)))

    def test_absorption_local_rewrite(self):
        # (x AND y) OR x = x; local aliases collapse the whole DAG.
        g=[('and',[0,1]),('or',[2,0])]
        self.assertTrue(replay(10,2,g,3))
        self.assertEqual(rewrite(2,g,3),([],0))

    def test_bad_topology(self):
        self.assertFalse(replay(0,2,[('and',[0,2])],2))
        self.assertFalse(replay(0,2,[('not',[0,1])],2))
        self.assertFalse(replay(0,2,[('xor',[0,1])],2))

    def test_compact_shares_duplicate_gates(self):
        g=[('and',[0,1]),('and',[1,0]),('or',[2,3])]
        self.assertEqual(compact(2,g,4),([('and',[0,1])],2))

    def test_seven_input_antitone(self):
        t=sum(int(x.bit_count()<3)<<x for x in range(128))
        r=decreasing(t,7,.1,8)
        self.assertIsNotNone(r)
        self.assertTrue(replay(t,7,*r))
        q=rewrite(7,*r)
        self.assertLessEqual(len(q[0]),len(r[0]))
        self.assertTrue(replay(t,7,*q))


if __name__=='__main__':unittest.main()

