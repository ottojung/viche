"""Deterministic tests of the research machinery; no desk or compiler."""
import itertools
import random
import unittest
from census import active, compress, expand, restrict, Orbits, Floors, QueryFloors, orbit_signature
from emit import fixed, permuted, permutation, general_permutation, bind

class TestValue(unittest.TestCase):
    def test_namespace_relative_and_absolute_transport(self):
        from emit import rename_exact_namespace,split_scoped_open
        old="PEqualNP.Outside.V_meta_42__k3";new="PEqualNP.Outside.Target.Base"
        text=old+".X V_meta_42__k3.X "+old+"_aux.Y V_meta_42__k3_aux.Y Other.V_meta_42__k3.X LongerV_meta_42__k3.X"
        self.assertEqual(rename_exact_namespace(text,old,new),
            new+".X "+new+".X "+new+".Aux.Y "+new+".Aux.Y Other.V_meta_42__k3.X LongerV_meta_42__k3.X")
        self.assertEqual(split_scoped_open("end A\n\nopen A B in\n"),("end A\n\n","open A B in\n"))

    def test_compress_expand(self):
        rng=random.Random(711)
        for n in range(1,7):
            for _ in range(12):
                pos=tuple(sorted(rng.sample(range(n),rng.randrange(n+1))))
                t=expand(rng.getrandbits(1<<len(pos)),len(pos),pos,n)
                v,m,a=compress(t,n)
                self.assertEqual(t,expand(v,m,a,n))
                self.assertEqual(a,active(t,n))
                for i in range(n):
                    for b in (0,1):
                        r=restrict(t,i,b,n)
                        for x in range(1<<(n-1)):
                            y=(x&((1<<i)-1))|((x>>i)<<(i+1))|(b<<i)
                            self.assertEqual(r>>x&1,t>>y&1)
    def test_orbits(self):
        rng=random.Random(125)
        orb=Orbits()
        for n in range(1,7):
            for _ in range(4):
                t=rng.getrandbits(1<<n)
                z,m,_=compress(t,n)
                expect=min(sum((z>>sum(((x>>j)&1)<<i for i,j in enumerate(p))&1)<<x
                    for x in range(1<<m)) for p in itertools.permutations(range(m)))
                self.assertEqual(orb.canon(t,n),(m,expect))
    def test_permutations(self):
        rng=random.Random(909)
        for n in range(1,7):
            for _ in range(8):
                z=rng.getrandbits(1<<n)
                a=tuple(rng.sample(range(6),n))
                t=expand(z,n,a)
                p=general_permutation(t,z,n)
                self.assertTrue(all((t>>sum(((x>>j)&1)<<i for i,j in enumerate(p))&1)==z>>x&1
                                    for x in range(1<<n)))
                q=tuple(rng.sample(range(6),6))
                z6=permuted(t,q)
                self.assertEqual(permuted(t,permutation(t,z6)),z6)
                for j in range(6):
                    for b in (0,1):
                        self.assertEqual(compress(fixed(t,j,b),6)[:2],
                                         compress(restrict(t,j,b,6),5)[:2])
    def test_floor(self):
        # Trusted XOR2 size 4; adding an essential OR input costs >=1.
        f=Floors([dict(table=6,n=2,lower=4,bytes=100)])
        self.assertEqual(f.lower(6,2)[0],4)
        self.assertEqual(f.lower(0xf6,3)[0],5)
        self.assertEqual(f.lower(0,6)[0],0)
        self.assertEqual(f.lower(0xff,3)[0],0)
    def test_lazy_floors_exactly_match_eager(self):
        rng=random.Random(1201)
        facts=[dict(table=rng.getrandbits(1<<n),n=n,lower=rng.randrange(n,15),bytes=i)
               for n in range(2,6) for i in range(12)]
        facts.extend([dict(table=6,n=2,lower=4,bytes=100),
                      dict(table=6,n=2,lower=4,bytes=20)])
        eager=Floors(facts);lazy=QueryFloors(facts)
        for f in facts:
            n=f['n'];t=f['table']
            self.assertEqual(lazy.lower(t,n),eager.lower(t,n))
            self.assertEqual(lazy.lookup(t,n),eager.lookup(t,n))
        for _ in range(25):
            n=4;t=rng.getrandbits(1<<n)
            self.assertEqual(lazy.lower(t,n),eager.lower(t,n))
        self.assertEqual(QueryFloors(facts[-2:]).lookup(6,2)['bytes'],20)
        # A signature collision must never be treated as equality.
        seen={};orb=Orbits()
        for t in range(1,1<<16,19):
            key=orbit_signature(t,4)
            if active(t,4)!=tuple(range(4)):continue
            if key in seen and orb.canon(t,4)!=orb.canon(seen[key],4):
                f=dict(table=seen[key],n=4,lower=9,bytes=50)
                self.assertIsNone(QueryFloors([f]).lookup(t,4))
                break
            seen[key]=t
        else:self.fail("expected invariant collision")

    def test_bind(self):
        t=123;k=7
        fn=f"PEqualNP.MetaComplexity.HasCircuitSize 6 (fun x : Fin 6 → Bool => ({t} : ℕ).testBit (PEqualNP.MetaComplexity.tableIndex x))"
        gap=dict(id="L-meta-123",template=fn+" @@VALUE@@ ∧ ∀ t : ℕ, "+fn+" t → @@VALUE@@ ≤ t",
                 file_form="lean/PEqualNP/Outside/V_meta_123__k<k>.lean",value_holes=2,value_max=8)
        result=bind(gap,t,k)
        self.assertEqual(result["file"],"lean/PEqualNP/Outside/V_meta_123__k7.lean")
        self.assertEqual(result["module"],"PEqualNP.Outside.V_meta_123__k7")
        self.assertNotIn("@@VALUE@@",result["statement"])
        self.assertIn("@@VALUE@@",gap["template"])
        for key,bad in [("value_holes",1),("value_max",6),("value_max",True),
                        ("file_form","/tmp/unsafe<k>"),("id","L-meta-../3"),
                        ("template",gap["template"].replace("123","124"))]:
            with self.subTest(key=key),self.assertRaises(ValueError):
                bind(dict(gap,**{key:bad}),t,k)
        with self.assertRaises(ValueError):bind(gap,t,True)
if __name__=="__main__":unittest.main()
