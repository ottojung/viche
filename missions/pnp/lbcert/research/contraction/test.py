import random,unittest
from general import lower,identify,restrict,X,FULL
from bounds import lower as positive,base
class Test(unittest.TestCase):
    def test_restriction(self):
        rng=random.Random(17)
        for _ in range(30):
            t=rng.getrandbits(128);i,j=rng.sample(range(7),2)
            for neg in (False,True):
                u=identify(t,i,j,neg)
                for x in range(128):
                    bit=((x>>i)&1)^neg
                    src=(x&~(1<<j))|(bit<<j)
                    self.assertEqual((u>>x)&1,(t>>src)&1)
    def test_constructive_controls(self):
        rng=random.Random(25)
        for _ in range(100):
            v=X[:4]+[0,FULL]
            for k in range(5):
                a,b=rng.choices(v,k=2)
                if rng.randrange(2):a^=FULL
                if rng.randrange(2):b^=FULL
                t=a&b
                v.append(t)
                self.assertLessEqual(lower(t),k+1)
    def test_monotone(self):
        for f in [(3,5,6),(1,2,4),(7,),(3,12,48)]:
            t=sum(1<<r for r in range(128) if any(r&m==m for m in f))
            self.assertGreaterEqual(lower(t),positive(f))
            self.assertGreaterEqual(positive(f),base.lower(f)[0])
if __name__=='__main__':unittest.main()
