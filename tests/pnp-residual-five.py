"""Offline regressions: exact mapping, proof-plan coverage, source and route guards."""
import itertools,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp import value_research,validate
from missions.pnp.lbcert.research.residual5 import library,planner,emit,equiv,route,audit

D=library.HERE
FIXTURES=json.loads((D/'fixtures.json').read_text())
b=library.b

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib=library.Library()
        cls.pl=planner.Planner(cls.lib)
        cls.bases=json.loads((D/'bases.json').read_text())

    def test_census_and_exact_orbits(self):
        rows=json.loads((D/'census.json').read_text())
        self.assertEqual(len(rows),180)
        self.assertEqual(len({r['table'] for r in rows}),180)
        self.assertEqual(sum(r['status']=='stronger' for r in rows),68)
        self.assertEqual(len(self.lib.index),2619)
        for r in self.bases:
            f=library.check_base(r)
            for p in itertools.permutations((0,2,3,5,6)):
                g=tuple(sorted(library.remap(m,p) for m in f))
                self.assertGreaterEqual(self.lib.lower(g)[0],r['bound'])
                self.assertTrue(all(library.ge.truth(g,a) and not library.ge.truth(g,z)
                                    for a,z in self.lib.pairs(g)))
                self.assertTrue(all(not library.ge.truth(g,a) and library.ge.truth(g,z)
                                    for a,z in self.lib.pairs(g,True)))
        with self.assertRaises(ValueError):library.Library([dict(self.bases[0],pairs=[[0,31]])])

    def check_plan(self,f,K,seen):
        if (f,K) in seen:return
        seen.add((f,K))
        _,plan=self.pl.plan(f,K);kind=plan[0]
        if kind=='zero':self.assertEqual(K,0);return
        if kind=='base':
            self.assertGreaterEqual(self.lib.find(f)[0]['bound'],K);return
        if kind=='one':
            _,i,c,k=plan;g=b.rest(f,i,c)
            self.assertTrue(b.active(f)>>i&1 and b.nonconstant(g))
            self.assertEqual(k+1,K);self.check_plan(g,k,seen);return
        if kind=='two':
            _,i,k=plan;self.assertEqual(k+2,K)
            for c in (False,True):
                g=b.rest(f,i,c);self.assertTrue(b.nonconstant(g))
                self.check_plan(g,k,seen)
            return
        self.assertEqual(kind,'three')
        vs=b.indices(b.active(f));opts=plan[1]
        for i,j,s,u in ((i,j,s,u) for i,j in itertools.combinations(vs,2)
                       for s,u in itertools.product((False,True),repeat=2)):
            def covers(q):
                a,c,cap=q
                if a==i:return b.active(b.rest(f,j,not u))>>i&1 and cap+(3 if c!=s else 2)>=K
                if a==j:return b.active(b.rest(f,i,not s))>>j&1 and cap+(3 if c!=u else 2)>=K
                return False
            self.assertTrue(any(covers(q) for q in opts))
        for i,c,k in opts:self.check_plan(b.rest(f,i,c),k,seen)

    def test_cost_plans_and_emission(self):
        seen=set()
        for q in FIXTURES:
            n=q['width'];t=q['table'];B,f,paid=self.lib.bound(t,n)
            K=B if q['cohort'].startswith('value') else q['k']-1
            self.assertGreater(K,b.lower(f)[0])
            self.check_plan(f,K,seen)
            old=emit.Emitter(n,bool(paid),self.lib);old.emit(f)
            opt=emit.Emitter(n,bool(paid),self.lib,self.pl);opt.emit(f,K)
            self.assertGreater(opt.bases,0)
            if q['cohort'].startswith('value'):
                m,raw,dig=emit.build_value(q['packet'],n,q['witness'],self.lib)
                self.assertIn(b'lemma lower',raw)
                self.assertEqual(validate.validate(m,raw),dig)
                self.assertEqual(emit.build_value(q['packet'],n,q['witness'],self.lib)[1],raw)
                with self.assertRaises(ValueError):emit.build_value(q['packet'],n,([],0),self.lib)
            else:
                m=q['packet'];raw,dig=equiv.build(m,q['witness'],self.lib)
                self.assertEqual(validate.validate(m,raw),dig)
                self.assertIsNone(equiv.parse('¬ ('+m['statement']+')'))
            self.assertIn(b'base v',raw)
            self.assertIn(b'decide +kernel',raw)

    def test_value_research_hook_and_packet_guards(self):
        for q in FIXTURES:
            if not q['cohort'].startswith('value'):continue
            p=q['packet']
            with patch.object(route,'witness',return_value=q['witness']):
                r,raw=value_research.make_candidate(p,'/nonexistent','fixture',2)
                self.assertEqual(r['method'],'residual-five')
                self.assertEqual(r['value'],q['k'])
                self.assertFalse(r['local_lean_checked'])
                self.assertEqual(len(raw),r['bytes'])
                self.assertIsNone(route.value_candidate(dict(p,value_max=q['k']-1),'fixture'))
                self.assertIsNone(route.value_candidate(dict(p,imports=[]),'fixture'))
            with patch.object(route,'witness',return_value=([],0)):
                self.assertIsNone(route.value_candidate(p,'fixture'))

    def test_independent_screen_control(self):
        row=min(self.bases,key=lambda x:x['nodes'])
        r=audit.exclude(row,seconds=3)
        self.assertEqual(r['status'],'none')

if __name__=='__main__':unittest.main()
