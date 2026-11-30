import unittest
from missions.pnp.lbcert.research.value_factor.pair import joint,parse,statement,emit

class Tests(unittest.TestCase):
    def test_positive_only(self):
        s=statement(3,128,240,3)
        self.assertEqual(parse(s),(3,128,240,3))
        self.assertIsNone(parse('¬ ('+s+')'))
        self.assertIsNone(parse(s.replace('a < 3 + k','a < 4 + k')))
        sol=joint(3,128,240,3)
        meta=dict(id='L-meta-123',file='lean/PEqualNP/Outside/L_meta_123.lean',
                  module='PEqualNP.Outside.L_meta_123',statement=s,imports=['PEqualNP.Defs'])
        self.assertEqual(len(emit(meta,sol)[1]),64)
        with self.assertRaises(ValueError):emit(dict(meta,statement='¬ ('+s+')'),sol)
    def test_share(self):
        sol=joint(3,128,127,3)
        self.assertIsNotNone(sol)
        self.assertEqual(len(sol[0]),3)
        self.assertIsNone(joint(3,128,127,2))

if __name__=='__main__':unittest.main()
