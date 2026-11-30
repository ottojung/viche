import random,unittest
from decomp import I,Solver,candidates,embed
from two_bit import Solver as Two,candidates as two_candidates

def table(n,f):
    return sum(int(f(*[(a>>i)&1 for i in range(n)]))<<a for a in range(1<<n))

def project(a,inds):
    return sum(((a>>i)&1)<<j for j,i in enumerate(inds))

class Tests(unittest.TestCase):
    def check_one(self,n,t):
        for S,R,C,h,g in candidates(n,t):
            self.assertTrue(I.monotone(len(S)+len(C),h))
            self.assertTrue(I.monotone(1+len(R)+len(C),g))
            for a in range(1<<n):
                z=(h>>project(a,S+C))&1
                self.assertEqual((g>>(z+2*project(a,R+C)))&1,(t>>a)&1)
    def check_two(self,n,t):
        for S,R,hs,g in two_candidates(n,t):
            for a in range(1<<n):
                z=sum(((h>>project(a,S))&1)<<b for b,h in enumerate(hs))
                self.assertEqual((g>>(z+4*project(a,R)))&1,(t>>a)&1)
    def test_one(self):
        t=table(5,lambda a,b,c,d,e:((a&b)|c)&(d|e))
        self.assertTrue(list(candidates(5,t)))
        self.check_one(5,t)
        for u in (t,t^I.full(5)):
            w=Solver().witness(5,u,seconds=3)
            self.assertIsNotNone(w)
            self.assertTrue(I.replay(5,u,*w))
    def test_two(self):
        t=table(5,lambda a,b,c,d,e:(a&b&d)|(a&c&e))
        self.assertTrue(any(S==(0,1,2) for S,*_ in two_candidates(5,t)))
        self.check_two(5,t)
        w=Two().witness(5,t,seconds=3)
        self.assertIsNotNone(w)
        self.assertTrue(I.replay(5,t,*w))
    def test_random(self):
        r=random.Random(20261130)
        n=5
        inputs=[table(n,lambda *a,i=i:a[i]) for i in range(n)]
        for _ in range(30):
            ts=list(inputs)
            for j in range(6):
                a,b=r.sample(ts,2);ts.append(a&b if r.randrange(2) else a|b)
            self.check_one(n,ts[-1]);self.check_two(n,ts[-1])
    def test_nonmonotone(self):
        t=table(5,lambda a,b,c,d,e:a^b)
        self.assertIsNone(Solver().witness(5,t))
        self.assertIsNone(Two().witness(5,t))

if __name__=='__main__':unittest.main()
