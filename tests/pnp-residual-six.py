"""Offline six-input orbit, proof source, and fallback guards."""
import itertools,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp import validate,value_research
from missions.pnp.lbcert.research.residual5 import library as five,emit,equiv,route as r5
from missions.pnp.lbcert.research.residual6 import library,route

class Tests(unittest.TestCase):
    def test_bases(self):
        lib=library.Library()
        self.assertEqual(lib.six_count,32)
        audit=json.loads((library.HERE/'audit.json').read_text())
        self.assertEqual(len(audit),32)
        self.assertTrue(all(r['status']=='none' for r in audit))
        for r in json.loads((library.HERE/'screen.json').read_text()):
            if r['status']!='candidate-base' or r['cheap']['status']!='none':continue
            f=five.terms(r['table'],6)
            for pm in itertools.permutations((0,1,2,4,5,6)):
                g=tuple(sorted(five.remap(x,pm) for x in f))
                self.assertEqual(lib.find(g)[0]['bound'],r['bound'])
                self.assertTrue(all(five.ge.truth(g,a) and not five.ge.truth(g,z) for a,z in lib.pairs(g)))
                self.assertTrue(all(not five.ge.truth(g,a) and five.ge.truth(g,z) for a,z in lib.pairs(g,True)))
        bad=next(r for r in json.loads((library.HERE/'screen.json').read_text()) if r['status']=='candidate-base' and r['cheap']['status']=='none')
        with self.assertRaises(ValueError):library.Library([dict(bad,pairs=[[0,63]])])
    def test_sources(self):
        for q in json.loads((library.HERE/'fixtures.json').read_text()):
            with patch.object(r5,'witness',return_value=q['witness']):
                p=q['packet']
                if q['cohort']=='value7':
                    r,raw=route.value_candidate(p,'fixture')
                    self.assertEqual(r['value'],q['goal'])
                    self.assertEqual(value_research.make_candidate(p,'/nonexistent','fixture',2)[0]['method'],'residual-six')
                    self.assertIsNone(route.value_candidate(dict(p,value_max=q['goal']-1),'fixture'))
                else:r,raw=route.equivalence_candidate(p)
                self.assertFalse(r['local_lean_checked'])
                self.assertEqual(r['method'],'residual-six')
                self.assertIn(b'base v',raw)
                self.assertEqual(r['sha256'],q['digest'])
            with patch.object(r5,'witness',return_value=([],0)):
                self.assertIsNone(route.value_candidate(p,'fixture') if q['cohort']=='value7' else route.equivalence_candidate(p))
if __name__=='__main__':unittest.main()
