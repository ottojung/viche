import random,unittest
from bounds import combined,base
class Tests(unittest.TestCase):
    def test_constructive_controls(self):
        rng=random.Random(20261130)
        n=5
        inputs=[sum(((x>>i)&1)<<x for x in range(1<<n)) for i in range(n)]
        for _ in range(100):
            ts=list(inputs)
            for j in range(1,8):
                a,b=rng.sample(ts,2);t=a&b if rng.randrange(2) else a|b
                ts.append(t)
                f=base.normalize(x for x in range(1<<n) if t>>x&1)
                free,mono,total=combined(f)
                self.assertLessEqual(free,mono)
                self.assertLessEqual(mono,j)
                self.assertLessEqual(total,j)
if __name__=='__main__':unittest.main()
