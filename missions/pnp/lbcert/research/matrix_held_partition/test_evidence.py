"""Small independent controls for partition-pruned certificates."""
import json,itertools,subprocess,tempfile,unittest,shutil,random
from pathlib import Path
from independent_controls import forward,ins
from zdd_codec import make,expand,code,uncode
from pack import encode
from compress_budget import decode
D=Path(__file__).resolve().parent
def read(name):return json.loads((D/name).read_text())
class Evidence(unittest.TestCase):
 def test_held(self):
  w=read('held-witness.json');v=ins(6,6)
  for op,(a,b) in w['witness'][0]:v.append(v[a]&v[b] if op=='and' else v[a]|v[b])
  self.assertEqual(v[w['witness'][1]],w['table']);self.assertEqual(len(v)-12,15)
  old=read('cert-held-results.json');new=read('partition-cert-results.json')
  self.assertEqual(len(old),2);self.assertEqual(len(new),2)
  for a,b in zip(old,new):
   self.assertEqual(a['canonical'],b['canonical']);self.assertEqual(a['k']+a['saved']+1,15)
   self.assertLess(b['states'],a['states']);self.assertLess(b['bytes'],a['bytes'])
   self.assertTrue(b['verify'].startswith('verified states='))
 def test_zdd(self):
  rng=random.Random(36);d=list(range(1,16))
  rows=set()
  for _ in range(1000):
   b=rng.randrange(1,7);n=rng.randrange(1,min(4,b+1)+1)
   rows.add((b,n,*sorted(rng.sample(d,n))))
  for order in (d,d[::-1]):
   for bylen in (False,True):
    nodes,roots=make(rows,order,bylen)
    self.assertEqual(uncode(code(nodes),len(nodes)),nodes)
    self.assertEqual(set(expand(nodes,roots,order)),rows)
 def test_controls_record(self):
  self.assertEqual(sum(x['comparisons'] for x in read('independent-controls.json')),1434)
 @unittest.skipUnless(shutil.which('cc'),'C compiler unavailable')
 def test_rebuild(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)
   for name in ('pattern','tree_prune','tree_partition','dump_partition','verify_partition'):
    subprocess.run(['cc','-O3','-Wall','-Wextra','-Werror',str(D/(name+'.c')),'-o',str(p/name)],check=True,timeout=30)
   f=forward(2,3,3)
   for name in ('pattern','tree_prune','tree_partition'):
    for target in (1,3,7,11,21,35,42,62):
     for k in range(4):
      q=subprocess.run([str(p/name)],input=f'2 3 {k} 1000000 {target}\n',capture_output=True,text=True,check=True,timeout=10)
      self.assertEqual(q.stdout.split()[0],'found' if target in f[k] else 'none')
   # A small nontrivial exclusion. Generate the partition certificate
   # from scratch, then use the independent exhaustive partition checker.
   q=subprocess.run([str(p/'dump_partition'),str(p/'states')],input='4 4 8 1000000 893\n',capture_output=True,text=True,check=True,timeout=15)
   self.assertTrue(q.stdout.startswith('none '))
   rows=[tuple(map(int,l.split())) for l in (p/'states').read_text().splitlines()]
   raw,_=encode(rows,4,4,893,8);(p/'cert').write_bytes(raw)
   a=subprocess.run([str(p/'verify_partition'),'4','4','893','8',str(p/'cert')],capture_output=True,text=True,check=True,timeout=15)
   self.assertTrue(a.stdout.startswith('verified states='))
   (p/'cert').write_bytes(raw[:-1])
   a=subprocess.run([str(p/'verify_partition'),'4','4','893','8',str(p/'cert')],capture_output=True,text=True,timeout=15)
   self.assertNotEqual(a.returncode,0)
if __name__=='__main__':unittest.main()
