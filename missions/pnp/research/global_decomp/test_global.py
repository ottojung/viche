"""Deterministic positive controls; no network, desk, or Lean access."""
import json,random,unittest
from pathlib import Path
import peel,exact_profile,semantic_cover,semantic_cover_cached,crown_compressed
import signed_care as sc

def scalar(n,g,o,x):
    v=[(x>>i)&1 for i in range(n)]
    for op,a,b in g:
        assert 0<=a<len(v) and 0<=b<len(v)
        v.append(v[a]&v[b] if op==0 else v[a]|v[b] if op==1 else 1^v[a])
    return v[o]

def matrix(n,rows,g,o):
    return all(scalar(2*n,g,o,(1<<i)|(1<<(n+j)))==((rows[i]>>j)&1)
               for i in range(n) for j in range(n))

class Tests(unittest.TestCase):
    def test_peel(self):
        rng=random.Random(271)
        for n in range(2,9):
            for _ in range(12):
                rows=[rng.randrange(1<<n) for i in range(n)]
                if all(x==0 for x in rows) or all(x==(1<<n)-1 for x in rows):continue
                for mono in (False,True):
                    rules,b=peel.plan(rows,rng,'mono' if mono else 'both')
                    for i in range(n):
                        for j in range(n):
                            v=next((z for z,a,c in rules if a>>i&1 and c>>j&1),b)
                            self.assertEqual(v,rows[i]>>j&1)
                    g,o=peel.make(rows,rules,b,rng,mono)
                    self.assertTrue(matrix(n,rows,g,o))
                    if mono:self.assertTrue(all(op!=2 for op,a,b in g))
    def test_profile(self):
        t=sum(1<<x for x in range(8) if x.bit_count()>=2)
        for mono in (True,False):
            w,r=exact_profile.solve(3,t,(3,1,1),5,mono,17)
            self.assertIsNotNone(w,r)
            self.assertTrue(exact_profile.verify(3,t,*w))
        w,r=exact_profile.solve(2,6,(2,1,1),5,False,17)
        self.assertIsNotNone(w,r)
        self.assertTrue(exact_profile.verify(2,6,*w))
    def test_cover(self):
        for module in (semantic_cover,semantic_cover_cached):
            for n,t,k,mono,depth in [(3,273,5,False,3),(3,238,7,True,5),(4,33825,10,True,3)]:
                w,r=module.solve(n,t,k,mono,depth,10,41,'or')
                self.assertIsNotNone(w,r)
                self.assertTrue(matrix(n,[(t>>(i*n))&((1<<n)-1) for i in range(n)],*w))
                self.assertLessEqual(len(w[0]),k)
    def test_index(self):
        rng=random.Random(271)
        for n,mono,depth in [(3,True,5),(3,False,4),(4,True,4)]:
            cost,levels,inp=semantic_cover_cached.library(n,mono,depth)
            index=semantic_cover_cached.producer_index(n,mono,depth,1,1000000)
            full=(1<<(n*n))-1
            for v in rng.sample(list(cost),60):
                self.assertEqual(set(index.get(v,())),set(semantic_cover.producers(v,cost,levels,full,mono,1,1000000,rng)))
    def test_quotient(self):
        self.assertEqual(len(crown_compressed.domain(2)[2]),36)
        self.assertEqual(len(crown_compressed.domain(4)[2]),136)
        g=[(1,4,5),(1,6,7),(1,5,9),(1,4,9),(1,8,7),(1,8,6),(0,0,10),(0,1,11),(0,2,12),(0,3,13),(1,14,15),(1,16,17),(1,18,19)]
        w=crown_compressed.quotient_witness(2,g,20)
        self.assertEqual(len(w[0]),21)
        self.assertTrue(matrix(8,[(15<<(4*(i//4)))^(1<<i) for i in range(8)],*w))
    def test_recorded_peel(self):
        d=json.loads(Path(__file__).with_name('peel32-results.json').read_text())
        w=d['best']
        self.assertEqual(w['cost'],len(w['gates']))
        self.assertTrue(matrix(32,d['rows'],w['gates'],w['output']))
if __name__=='__main__':unittest.main()
