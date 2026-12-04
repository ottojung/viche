"""Independent replay and permutation-index coverage; no live state."""
import collections,json,sys,time,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp.lbcert.research.microcircuits import library as micro
from missions.pnp.lbcert.research.value_interval import interval
from missions.pnp.lbcert.research.value_factor import factoring
from missions.pnp.lbcert.research.residual5 import census,route

class Tests(unittest.TestCase):
    def test_all_orbits(self):
        rows,index,_=micro.load()
        self.assertEqual(collections.Counter(r['n'] for r in rows),{1:1,2:2,3:5,4:20,5:180})
        for n in range(1,6):
            want={t for t in census.monotone(n) if 0<t<interval.full(n)
                  and len(interval.support(n,t))==n}
            have={int(k.split(':')[1]) for k in index if k.startswith(f'{n}:')}
            self.assertEqual(want,have)
        for k in index:
            n,t=map(int,k.split(':'))
            es=micro.lookup(n,t);self.assertTrue(es)
            for e in es:
                g,o=interval.emit(e,n)
                self.assertTrue(factoring.replay(t,n,g,o))
                self.assertLessEqual(len(g),rows[index[k][0]]['upper'])
    def test_dual_and_support_compression(self):
        s=micro.Solver(width=4,interpolation=False,max_splits=7)
        for t in [3900735488,4276676736,4008241312]:
            self.assertTrue(micro.lookup(5,t))
            for n in (5,6,7):
                f=interval.expand(n,t,tuple(range(1,n))[:5] if n>5 else tuple(range(5)))
                for target in (f,interval.full(n)^f):
                    w=s.witness(n,target,seconds=1)
                    self.assertIsNotNone(w)
                    self.assertTrue(factoring.replay(target,n,*w))
    def test_residual_helper_improvement(self):
        from missions.pnp.lbcert.research.residual5 import library
        t=next(q['table'] for q in json.loads((micro.HERE/'fixtures.json').read_text()) if q['gid']=='L-meta-76936')
        B,f,paid=library.default().bound(t,6)
        w=route.witness(t,6,paid,B+paid,1.5)
        self.assertTrue(factoring.replay(t,6,*w))
        self.assertEqual(len(w[0]),B+paid)
if __name__=='__main__':unittest.main()
