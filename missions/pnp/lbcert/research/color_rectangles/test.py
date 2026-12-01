"""Independent finite controls for conflict coloring and orbit projection."""
import itertools,json,time,unittest
from pathlib import Path
import symmetry as s
from repair import run
D=Path(__file__).resolve().parent

class Tests(unittest.TestCase):
    def test_conflict_equivalence_exhaustive(self):
        for z in range(1<<9):
            rows=[(z>>(3*i))&7 for i in range(3)]
            cells=[(i,j) for i in range(3) for j in range(3) if not rows[i]>>j&1]
            for mask in range(1<<len(cells)):
                group=[p for i,p in enumerate(cells) if mask>>i&1]
                indep=all(not (rows[a]>>d&1 or rows[c]>>b&1)
                          for (a,b),(c,d) in itertools.combinations(group,2))
                sound=all(not rows[a]>>d&1 for a,b in group for c,d in group)
                self.assertEqual(indep,sound)
    def test_known_seeds_and_near(self):
        for key in ('9348','10025'):
            d=json.loads((D/(key+'.json')).read_text())
            self.assertTrue(s.audit(d['rows'],d['nc'],d['seed'],len(d['seed'])))
        d=json.loads((D/'9348-near.json').read_text())
        self.assertEqual(len(d['cover']),14)
        for a,b in d['cover']:
            self.assertGreater(a,0);self.assertGreater(b,0)
            self.assertTrue(all(not(d['rows'][i]&b) for i in s.bits(a)))
        missing=[i*21+j for i,r in enumerate(d['rows']) for j in range(21)
                 if not r>>j&1 and not any(a>>i&1 and b>>j&1 for a,b in d['cover'])]
        self.assertEqual(missing,[207,274])
    def test_projection_and_exact_pair(self):
        rows=[1,2,4,8,16];rp=[1,2,3,4,0]
        cp=s.automorphism(rows,5,rp)
        self.assertEqual(cp,rp)
        boxes=s.maximal(rows,5)
        by,reps=s.catalogue(rows,5,boxes,rp,cp)
        for m,o in by.items():
            independent=sum(1<<t for t,(i,j) in enumerate(reps)
                            if any(a>>i&1 and b>>j&1 for a,b in o))
            self.assertEqual(m,independent)
        masks=list(by);ix=s.Index(masks,len(reps))
        for u in range(1<<len(reps)):
            expected=any((a|b)&u==u for a in [0,*masks] for b in [0,*masks])
            hit=ix.pair(u,time.monotonic()+5)
            self.assertEqual(hit is not None,expected)
            if hit is not None:self.assertEqual(s.union(masks[i] for i in hit)&u,u)
    def test_repair_small(self):
        r=run([1,2],[(1,2),(1,2)],5)
        self.assertTrue(s.audit([1,2],2,r['cover'],2))
if __name__=='__main__':unittest.main()
