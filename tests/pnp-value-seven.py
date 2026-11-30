"""Offline tests for research-only seven-input candidates."""
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'missions/pnp/lbcert/research/value_seven'))
import binary,census7,emit7,improve7

class Seven(unittest.TestCase):
    def packet(self,t,k,w):
        f=f"PEqualNP.MetaComplexity.HasCircuitSize 7 (fun x : Fin 7 → Bool => ({t} : ℕ).testBit (PEqualNP.MetaComplexity.tableIndex x))"
        return dict(gid='L-meta-123',table=t,max=16,imports=['PEqualNP.Defs'],
                    template=f+' @@VALUE@@ ∧ ∀ t : ℕ, '+f+' t → @@VALUE@@ ≤ t',
                    file_form='lean/PEqualNP/Outside/V_meta_123__k<k>.lean',
                    value_holes=2,upper=k,witness=w)
    def test_binary_nand(self):
        t=(1<<127)-1
        gates=[('and',[0,1])]+[('and',[7+i-2,i]) for i in range(2,7)]
        gates.append(('not',[12]))
        q=self.packet(t,7,(gates,13))
        self.assertTrue(census7.audit(t,gates,13))
        self.assertEqual(improve7.binary_floor(t),7)
        meta,raw,digest=binary.build(q)
        self.assertEqual(meta['module'],'PEqualNP.Outside.V_meta_123__k7')
        self.assertIn(b'lemma lower',raw)
        self.assertEqual(len(digest),64)
        self.assertEqual(binary.build(q)[1],raw)
        with self.assertRaises(ValueError):binary.build(dict(q,witness=(gates,12)))
    def test_binary_increasing_and(self):
        t=1<<127
        gates=[('and',[0,1])]+[('and',[7+i-2,i]) for i in range(2,7)]
        q=self.packet(t,6,(gates,12))
        self.assertTrue(census7.audit(t,gates,12))
        meta,raw,digest=binary.build(q)
        self.assertEqual(meta['module'],'PEqualNP.Outside.V_meta_123__k6')
        self.assertIn(b'List.length_filter_le',raw)
        self.assertNotIn(b'lemma binary_lt',raw)
        self.assertEqual(len(digest),64)
        with self.assertRaises(ValueError):binary.build(dict(q,upper=7))

    def test_template_refusal(self):
        q=self.packet(1,7,([],0))
        for edits in ({'max':6},{'value_holes':1},{'file_form':'bad'},{'table':2}):
            with self.assertRaises(ValueError):emit7.bind(dict(q,**edits),7)
    def test_replay_refusal(self):
        self.assertFalse(census7.audit(1,[('and',[0,7])],7))
        self.assertFalse(census7.audit(1,[('not',[0,1])],7))
        self.assertFalse(census7.audit(1,[],7))
    def test_dual_upper(self):
        t=(1<<127)-1
        w=list(improve7.alternatives(t,1))
        self.assertTrue(w)
        for g,o in w:self.assertTrue(census7.audit(t,g,o))
    def test_permutation(self):
        # Restricted table with irrelevant variable positions; map exact inputs.
        t=sum(1<<x for x in range(128) if x&4 and x&64)
        p=emit7.mapping(t,8,2)
        self.assertEqual(set((p[2],p[6])),{0,1})
    def test_catalog_positive(self):
        q=self.packet(1,7,([],0))
        q.update(id=q['gid'],kind='value',offerable_now=True,pr_open=0,value_max=q['max'])
        self.assertEqual(len(census7.offered({'gaps':[q]})),1)
        self.assertEqual(census7.offered({'gaps':[dict(q,offerable_now=False),dict(q,pr_open=1)]}),[])
if __name__=='__main__':unittest.main()
