import random,unittest
from search import values,compact,rewrite
class Test(unittest.TestCase):
    def test_redundant(self):
        g=[('and',[0,1]),('or',[0,1]),('and',[3,4])]
        # (a & b) & (a | b) => a & b
        g2,o,_=rewrite(3,g,5,seconds=1)
        self.assertEqual(values(3,g2)[o],values(3,g)[5])
        self.assertLess(len(g2),3)
    def test_random(self):
        rng=random.Random(42)
        for _ in range(25):
            n=4;g=[(rng.choice(['and','or']),rng.sample(range(n+j),2)) for j in range(8)]
            o=n+len(g)-1;v=values(n,g)[o]
            g2,o2,_=rewrite(n,g,o,seconds=.05)
            self.assertEqual(values(n,g2)[o2],v)
            self.assertLessEqual(len(g2),len(g))
if __name__=='__main__':unittest.main()
