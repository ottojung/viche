"""Offline regression checks for bounded, untrusted live-tree candidate generation."""
from pathlib import Path
import itertools
import random
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'missions/pnp/lbcert/research/value_seven'))
import live_exact as live

def packet(n,negative=False):
    t=1<<((1<<n)-1)
    g=[('and',[0,1])]+[('and',[n+i-2,i]) for i in range(2,n)]
    out=2*n-2
    if negative:
        t^=(1<<(1<<n))-1;g.append(('not',[out]));out+=1
    f=f"PEqualNP.MetaComplexity.HasCircuitSize {n} (fun x : Fin {n} → Bool => ({t} : ℕ).testBit (PEqualNP.MetaComplexity.tableIndex x))"
    return dict(gid='L-meta-123',table=t,max=16,imports=['PEqualNP.Defs'],
                template=f+' @@VALUE@@ ∧ ∀ t : ℕ, '+f+' t → @@VALUE@@ ≤ t',
                file_form='lean/PEqualNP/Outside/V_meta_123__k<k>.lean',
                value_holes=2,upper=len(g),witness=(g,out))

def reference(words,p,k):
    mask=(1<<2*p)-1;goal=(1<<p)-1
    def cut(ws):
        s=0
        for w in ws:s|=w^(w>>p)
        return s&goal==goal
    def search(ws,k):
        if ws in ([goal],[mask^goal]):return True
        if k==0:return False
        for i,j in itertools.combinations(range(len(ws)),2):
            a,b=ws[i],ws[j];rest=[w for l,w in enumerate(ws) if l not in (i,j)]
            for z in (a&b,a|b,a&(mask^b),b&(mask^a)):
                for keep in ([],[a],[b],[a,b]):
                    child=[z]+keep+rest
                    if len(child)<=k and cut(child) and search(child,k-1):return True
        return False
    return any(cut(ws) and search(ws,k) for i in range(1,min(k+1,len(words))+1)
               for ws in map(list,itertools.combinations(words,i)))

class Tests(unittest.TestCase):
    def test_packet_and_polarity(self):
        for n in (6,7):
            for negative in (False,True):
                q=packet(n,negative);t=q['table'];pairs=live.critical(t,n)
                self.assertEqual(live.polarity(t,n),negative)
                self.assertEqual(len(pairs),n)
                meta,raw,dig=live.build(q,pairs,n)
                self.assertEqual(meta['module'],f"PEqualNP.Outside.V_meta_123__k{q['upper']}")
                self.assertIn(f"lemma reject : search {n-2} rows = false".encode(),raw)
                self.assertIn(f"Fin {n} → Bool".encode(),raw)
                self.assertEqual(len(dig),64)
                self.assertEqual(live.build(q,pairs,n)[1],raw)
                self.assertEqual("have hn : ∃ g ∈ C.gates".encode() in raw,negative)
                with self.assertRaises(ValueError):live.build(q,[(pairs[0][1],pairs[0][0])]+pairs[1:],n)
                with self.assertRaises(ValueError):live.build(dict(q,witness=([],0)),pairs,n)
                with self.assertRaises(ValueError):live.build(dict(q,table=t^1),pairs,n)
                # Width substitution must be simultaneous, even at P=16.
                more=(pairs*3)[:16]
                raw=live.build(q,more,n)[1]
                self.assertIn(b"abbrev W := BitVec 32",raw)
                self.assertIn(b"def sep (x : W) : BitVec 16",raw)
    @unittest.skipUnless(shutil.which('cc'),'C compiler unavailable')
    def test_screen(self):
        for n in (6,7):
            for neg in (False,True):
                q=packet(n,neg);p=live.critical(q['table'],n)
                self.assertEqual(live.screen(q['table'],n-2,p,n=n)['status'],'none')
                self.assertEqual(live.screen(q['table'],n-1,p,n=n)['status'],'found')
                self.assertIsNotNone(live.candidate(q,n=n)[1])
        q=packet(6);p=live.critical(q['table'],6)
        self.assertNotEqual(live.screen(q['table'],5,p,limit=1,n=6)['status'],'none')
    @unittest.skipUnless(shutil.which('cc'),'C compiler unavailable')
    def test_six_lease_helper(self):
        from missions.pnp import value_research
        for neg in (False,True):
            q=packet(6,neg)
            p=dict(id=q['gid'],kind='value',template=q['template'],
                   value_holes=q['value_holes'],value_max=q['max'],
                   file_form=q['file_form'],imports=q['imports'])
            r,data=value_research.make_candidate(p,"/nonexistent","fixture",2)
            self.assertEqual(r['method'],'live-exact')
            self.assertEqual(r['value'],q['upper'])
            self.assertFalse(r['local_lean_checked'])
            self.assertIsNotNone(data)
    @unittest.skipUnless(shutil.which('cc'),'C compiler unavailable')
    def test_independent_small_search(self):
        binary=live.cached_screen(Path(live.__file__).with_name('live_tree.c'),budget=5)
        self.assertIsNotNone(binary)
        rng=random.Random(20261201)
        for _ in range(20):
            t=rng.randrange(1,255);p=live.critical(t,3);w=live.words(p,3)
            for k in (0,1,2):
                inp=f'3 {len(p)} {k} 20000\n'+'\n'.join(f'{x:x}' for x in w)+'\n'
                r=subprocess.run([binary],input=inp,text=True,capture_output=True,timeout=2,check=True)
                self.assertEqual(r.stdout.strip(),'found' if reference(w,len(p),k) else 'none')
if __name__=='__main__':unittest.main()
