"""Reproduce saved monotone core evidence independently of proof publication."""
import collections,itertools,json,random,shutil,subprocess,tempfile,unittest
from pathlib import Path
from core_library import catalogue,transfer,mandatory
from restrict import replay,check
from lift import add_gate,table,mask
D=Path(__file__).resolve().parent
def data(name):return json.loads((D/name).read_text())

class Evidence(unittest.TestCase):
 def test_orbits_and_witnesses(self):
  classes,index=catalogue()
  r=data('core-complete.json')
  self.assertEqual(len(classes),190)
  self.assertEqual(len(index),65534)
  self.assertEqual(set(classes),{x['table'] for x in r})
  hist=collections.Counter()
  for x in r:
   self.assertEqual(x['lower'],x['upper'])
   self.assertEqual(len(x['witness'][0]),x['upper'])
   self.assertEqual(replay(4,4,x['witness']),x['table'])
   hist[x['lower']]+=1
   if x['lower']>x['old']:
    self.assertEqual(next(a['status'] for a in x['trials'] if a['k']==x['lower']-1),'none')
  self.assertEqual(dict(hist),{0:1,1:3,2:4,3:9,4:10,5:20,6:24,7:35,8:30,9:38,10:10,11:6})
  self.assertEqual(transfer(data('snapshot.json'),r,index),data('transfer-deep.json'))

 def test_full_witnesses(self):
  r=data('scan-results.json')+data('priority.json')+data('lift-results.json')
  lb={x['id']:x for x in data('transfer-deep.json')};seen={}
  for x in r:
   if x.get('witness') is None:continue
   w=x['witness'];self.assertEqual(replay(6,6,w),x['table'])
   self.assertGreaterEqual(len(w[0]),lb[x['id']]['lower'])
   seen[x['id']]=min(seen.get(x['id'],99),len(w[0]))
  self.assertEqual(len(seen),214)
  exact={g for g,k in seen.items() if k==lb[g]['lower']}
  self.assertEqual(exact,{x['id'] for x in data('exact-combined.json')})
  self.assertEqual(len(exact),11)
  # Verify the chosen restriction and mandatory count on all matched targets.
  for x in data('exact-combined.json'):
   z=x['transfer'];self.assertEqual(x['upper'],z['core_lower']+z['saved'])
   saving=check(6,6,x['witness'],z['rows'],z['cols'])
   self.assertIsNotNone(saving)
   self.assertEqual(saving[1],z['saved'])
   self.assertGreaterEqual(saving[0],z['saved'])

 def test_insert(self):
  # A gate insertion in an internal operand has more reach than
  # merely appending a gate to the output.
  w=([('and',[0,6])],12)
  q=add_gate(w,1,0,'or',{0})
  self.assertEqual(table(q),(1<<0)|(1<<6))
  self.assertEqual(len(q[0]),2)
  self.assertEqual(replay(6,6,q),table(q))
  a=[x for x in data('lift-results.json') if x['status']=='found']
  self.assertEqual(len(a),4)
  for x in a:
   self.assertEqual(replay(6,6,x['witness']),x['table'])
   self.assertEqual(len(x['witness'][0]),x['lower'])
   self.assertLess(x['upper'],x['old'])

 def test_restriction_controls(self):
  a=data('restriction-controls.json')
  self.assertEqual(a['random'],2273)
  self.assertEqual(a['actual'],34425)
  rng=random.Random(4923);count=0
  for _ in range(150):
   k=rng.randrange(1,12);g=[]
   for j in range(k):
    g.append((rng.choice(['and','or']),[rng.randrange(6+j) for _ in range(rng.randrange(3))]))
   rr=sorted(rng.sample(range(3),rng.randrange(1,4)))
   cc=sorted(rng.sample(range(3),rng.randrange(1,4)))
   if check(3,3,(g,6+k-1),rr,cc) is not None:count+=1
  self.assertGreater(count,10)

 @unittest.skipUnless(shutil.which('cc'),'C compiler unavailable')
 def test_native_controls(self):
  # Rebuild both engines and crosscheck a small subset against independent
  # forward enumeration, rather than executing the long historical benchmark.
  from controls import forward
  with tempfile.TemporaryDirectory() as tmp:
   for exe in ('mono','mono_critical'):
    f=Path(tmp)/exe
    subprocess.run(['cc','-O3','-Wall','-Wextra','-Werror',str(D/(exe+'.c')),'-o',str(f)],check=True,timeout=30)
    rr=forward(2,2,3)
    for t in (1,3,6,7,9,14):
     for k in range(4):
      a=subprocess.run([str(f)],input=f'2 2 {k} 1000000 {t}\n',capture_output=True,text=True,check=True,timeout=10)
      self.assertEqual(a.stdout.split()[0],'found' if t in rr[k] else 'none')

if __name__=='__main__':unittest.main()
