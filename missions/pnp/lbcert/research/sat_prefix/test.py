import unittest,random
from sat_prefix import masks,replay,boundary,ideals,solve,improve
try:
    import pysat
    AVAILABLE=True
except ImportError:
    AVAILABLE=False

class Tests(unittest.TestCase):
    def test_boundary_implies_monotone_table(self):
        rng=random.Random(83)
        for n in range(2,6):
            v=masks(n)
            for _ in range(30):
                for __ in range(5):
                    a,b=rng.sample(v,2);v.append(a&b if rng.randrange(2) else a|b)
                t=v[-1]
                b=list(boundary(n,t))
                for x in range(1<<n):
                    self.assertEqual(bool(t>>x&1),any(t>>y&1 and x&y==y for y in b))
    def test_closed_prefix(self):
        g=[('or',[0,1]),('and',[2,3]),('and',[0,2])]
        for p in ideals(3,g,2):
            replay(3,p,4)
        self.assertEqual(len(list(ideals(3,g,2))),2)
    @unittest.skipUnless(AVAILABLE,'optional python-sat absent')
    def test_completion(self):
        t=128
        w,r=solve(3,t,2,seconds=2)
        self.assertEqual(r['status'],'sat');self.assertEqual(replay(3,*w),t)
        w,r=solve(3,t,2,[('or',[0,1])],seconds=2)
        self.assertIsNone(w)
    @unittest.skipUnless(AVAILABLE,'optional python-sat absent')
    def test_held_target_known_prefix(self):
        t=340282366683228289807064332413079388160
        g=[('or',[1,2]),('or',[4,7]),('and',[6,8]),('or',[0,3]),('and',[3,5]),('and',[1,2]),('or',[9,11]),('and',[4,10]),('or',[5,12]),('and',[6,15]),('or',[14,16]),('and',[13,17])]
        self.assertEqual(replay(7,g,18),t)
        w,r=solve(7,t,12,g[:10],seconds=3)
        self.assertEqual(r['status'],'sat')
        self.assertEqual(replay(7,*w),t)
    @unittest.skipUnless(AVAILABLE,'optional python-sat absent')
    def test_small_monotone_and_antitone_improvement(self):
        t=128;g=[('and',[0,1]),('and',[1,2]),('and',[3,4])]
        w=improve(3,t,(g,5),2,seconds=3)
        self.assertIsNotNone(w);self.assertEqual(replay(3,*w),t)
        a=improve(3,t^255,(g+[('not',[5])],6),3,seconds=3)
        self.assertIsNotNone(a);self.assertEqual(a[0][-1][0],'not')
        self.assertEqual(replay(3,a[0][:-1],a[0][-1][1][0]),t)

if __name__=='__main__':unittest.main()
