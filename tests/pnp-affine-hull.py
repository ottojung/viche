"""Independent affine coefficient enumeration and literal source checks."""
import itertools
import json
import random
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from missions.pnp.lbcert.generators.affine_hull import gen as g
from missions.pnp import validate

def brute(n,k,R):
    pts=set()
    for co in itertools.product(range(k),repeat=len(R)):
        if sum(co)%k!=1:continue
        v=tuple(sum(a for p,a in zip(R,co) if p>>i&1)%k for i in range(n))
        if all(a in (0,1) for a in v):pts.add(sum(a<<i for i,a in enumerate(v)))
    return pts

class Tests(unittest.TestCase):
    def test_all_small_relations(self):
        total=0
        for n in range(1,4):
            for k in (2,3,4):
                for mask in range(1<<(1<<n)):
                    R=tuple(x for x in range(1<<n) if mask>>x&1)
                    actual=brute(n,k,R)
                    sign,cert=g.classify(n,k,R)
                    self.assertIs(sign,actual!=set(R),(n,k,R))
                    self.assertTrue(g.audit((n,k,R,sign,''),cert))
                    total+=1
        self.assertEqual(total,828)
    def test_residue_tables(self):
        rng=random.Random(22)
        for n,k in ((2,4),(4,3),(7,4)):
            for w,ms in rng.sample(g.weight_tables(n,k),min(64,k**n)):
                for x in range(1<<n):
                    actual=sum((w[i] if x>>i&1 else 0) for i in range(n))%k
                    self.assertEqual([t for t,m in enumerate(ms) if m>>x&1],[actual])
    def test_public_controls(self):
        q=json.loads((g.HERE/'controls.json').read_text())
        self.assertEqual(len(q),24)
        modes=set()
        for row in q:
            p=g.parse(row['statement']);self.assertIsNotNone(p)
            c=g.solve(p);self.assertIsNotNone(c)
            raw=g.emit(row['id'],row['statement'],p,c).encode()
            self.assertTrue(validate.validate(row,raw))
            self.assertTrue(g.matches(row['statement']))
            modes.add(p[3])
            # Negating the exact same proposition must never match.
            t=g.norm(row['statement'])
            if p[3]:
                # Check only the semantics of the opposite certificate.
                self.assertIsNone(g.solve(p[:3]+(False,p[4])))
            else:
                self.assertIsNone(g.solve(p[:3]+(True,p[4])))
            self.assertIsNone(g.parse(t.replace('∑ p ∈ R, c p) = 1','∑ p ∈ R, c p) = 0')))
        self.assertEqual(modes,{True,False})
    def test_reversed_layout(self):
        # The desk also posts `rel` first and `hull k rel = rel` last; the
        # same certificates apply, only the final equality changes direction.
        q=json.loads((g.HERE/'controls.json').read_text())
        seen=set()
        for row in q:
            t=g.norm(row['statement'])
            neg=t.startswith('¬ (')
            body=t[3:-1].strip() if neg else t
            if body.startswith('(') and body.endswith(')'):body=body[1:-1].strip()
            i=body.index('let rel :');j=body.rindex('rel = hull ')
            relp=body[i:j].strip();pre=body[:i].strip();k=body[j:].split()[3]
            rev='%s %s hull %s rel = rel'%(relp,pre,k)
            rev=('¬ (%s)'%rev) if neg else rev
            p0=g.parse(row['statement']);p1=g.parse(rev)
            self.assertIsNotNone(p1);self.assertEqual(p1[:4],p0[:4]);self.assertTrue(p1[5])
            self.assertIsNone(g.parse(rev.replace('hull %s rel = rel'%k,'hull %s rel = hull %s rel'%(k,k))))
            c=g.solve(p1);self.assertIsNotNone(c)
            fwd=g.emit(row['id'],row['statement'],p0,g.solve(p0))
            out=g.emit(row['id'],rev,p1,c)
            self.assertEqual(out.count('.symm'),fwd.count('.symm')-1)
            seen.add(neg)
        self.assertEqual(seen,{True,False})
    def test_composite_not_field(self):
        # Nonunit coefficient arithmetic in Z/4 is not Gaussian field division.
        R=(0,3,5,6)
        for k in (2,3,4):
            actual=brute(3,k,R)
            sign,c=g.classify(3,k,R)
            self.assertEqual(sign,actual!=set(R))
            self.assertTrue(g.audit((3,k,R,sign,''),c))
    def test_corrupted_certificate_rejected(self):
        self.assertFalse(g.audit((3,2,(0,1,2),True,''),(3,((0,1),(1,1)))))
        self.assertFalse(g.audit((3,4,(0,1),False,''),[((0,0,0),0)]))
        self.assertFalse(g.audit((3,3,(0,1),False,''),[((1,0,0),0)]))

if __name__=='__main__':unittest.main()
