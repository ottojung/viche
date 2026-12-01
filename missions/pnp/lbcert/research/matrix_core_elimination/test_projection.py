"""Static and independent mathematical projection controls; no Lean execution."""
import copy,json,random,unittest
from pathlib import Path
from emit_project import emit,evidence,INS,FULL
from restrict import replay
from core_library import mandatory
D=Path(__file__).resolve().parent
def data(name):return json.loads((D/name).read_text())
class Tests(unittest.TestCase):
 def test_static(self):
  packets={x['id']:x['packet'] for x in data('snapshot.json')}
  records=[x for x in data('core-plans.json') if x['best']]
  manifest={x['id']:x for x in data('projected-manifest.json')}
  self.assertEqual(len(records),2)
  for r in records:
   source,m=emit(packets[r['id']],r)
   for k in ('id','k','bytes','sha256','nodes','core','saved','pairs'):
    self.assertEqual(m[k],manifest[r['id']][k])
   self.assertLess(len(source),64*1024)
   with self.assertRaises(ValueError):emit(packets[r['id']],dict(r,k=r['k']-1))
   with self.assertRaises(ValueError):emit(packets[r['id']],dict(r,best=None))

 def test_projection_homomorphism(self):
  rng=random.Random(49231)
  for _ in range(4000):
   cells=rng.sample(range(36),16);m=sum(1<<x for x in cells);anchor=cells[0]
   def p(w):return (w&m)|((FULL^m) if w>>anchor&1 else 0)
   a,b=rng.getrandbits(36),rng.getrandbits(36)
   self.assertEqual(p(a&b),p(a)&p(b));self.assertEqual(p(a|b),p(a)|p(b))
   self.assertEqual(p(0),0);self.assertEqual(p(FULL),FULL)

 def test_constant_potential(self):
  rng=random.Random(622)
  for _ in range(1000):
   cells=rng.sample(range(36),rng.randrange(2,25));m=sum(1<<x for x in cells);anchor=cells[0]
   def p(w):return (w&m)|((FULL^m) if w>>anchor&1 else 0)
   def count(s):return sum(p(w) in (0,FULL) for w in s)
   def proj(s):return {p(w) for w in s if p(w) not in (0,FULL)}
   s={rng.getrandbits(36) for _ in range(6)}
   # deliberately include signals that become constants under restriction
   s.update((rng.getrandbits(36)&~m,m|(rng.getrandbits(36)&~m)))
   for a in list(s):
    for b in list(s):
     if a==b:continue
     for z in (a&b,a|b):
      if z in s or z in (0,FULL):continue
      for k in range(4):
       q=s-({a} if k&1 else set())-({b} if k&2 else set())|{z}
       self.assertLessEqual(count(s),count(q)+1)
       self.assertLessEqual(proj(q),proj(s)|{p(z)})
       if p(z) not in (0,FULL) and p(z) not in proj(s):
        self.assertNotIn(p(a),(0,FULL));self.assertNotIn(p(b),(0,FULL))
        self.assertNotEqual(p(a),p(b));self.assertLessEqual(count(s),count(q))

 def test_five_core(self):
  r=data('five-core-results.json');self.assertEqual(len(r),20)
  a=[x for x in r if x['status']=='matched'];self.assertEqual(len(a),6)
  for x in a:
   self.assertEqual(x['upper'],x['lower']);self.assertEqual(replay(6,6,x['witness']),x['table'])
   b=x['best'];rr=b['rows'];cc=b['cols'];t=x['table']
   mr,mc=mandatory(t,6,6)
   self.assertEqual(b['saved'],len(set(mr)-set(rr))+len(set(mc)-set(cc)))
   self.assertEqual(b['table'],sum((t>>(i*6+j)&1)<<(5*q+s) for q,i in enumerate(rr) for s,j in enumerate(cc)))
   self.assertEqual(x['upper'],b['k']+1+b['saved'])
   self.assertEqual(b['status'],'none')
if __name__=='__main__':unittest.main()
