"""Independent reproducible certificate-data and source-format controls."""
import hashlib,json,random,shutil,subprocess,tempfile,unittest
from pathlib import Path
from emit_cert_final import unpack,emit
from pack_states import encode,load
D=Path(__file__).resolve().parent
FIX=json.loads((D/'fixtures.json').read_text())
def decode(raw):
    t,k,values,groups=unpack(raw);out=[]
    for b,u,n,count,data in groups:
        prev=0;part=shift=seen=0
        for c in data:
            part|=(c&127)<<shift
            if c&128:shift+=7;continue
            key=prev+part;prev=key;part=shift=0
            a=[]
            for _ in range(n):
                key,v=divmod(key,len(values));a.append(values[v])
            assert key==0 and a==sorted(set(a),reverse=True)
            out.append((b,u,n,*reversed(a)));seen+=1
        assert not shift and seen==count
    return t,k,out

class TestData(unittest.TestCase):
    def test_roundtrip(self):
        for r in FIX:
            raw=bytes.fromhex(r['certificate_hex'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(),r['manifest']['certificate_sha256'])
            t,k,states=decode(raw)
            self.assertEqual(len(states),len(set(states)))
            self.assertEqual(encode(states,t,k)[0],raw)

    def test_coverage(self):
        rng=random.Random(4864);full=(1<<25)-1
        for _ in range(1000):
            t=rng.randint(1,full-1);w=[rng.randint(0,full) for _ in range(rng.randrange(11))]
            ps=[i for i in range(25) if t>>i&1];qs=[i for i in range(25) if not t>>i&1]
            for u in (False,True):
                direct=all(any(((x>>i&1)!=(x>>j&1)) if u else ((x>>i&1) and not(x>>j&1)) for x in w) for i in ps for j in qs)
                packed=True
                for i in ps:
                    c=0
                    for x in w:
                        if x>>i&1:c|=full^x
                        elif u:c|=x
                    if c&(full^t)!=full^t:packed=False;break
                self.assertEqual(direct,packed)

    def test_php_pool(self):
        d=json.loads((D/'php-pool.json').read_text());cs=[tuple(x) for x in d['clauses']]
        self.assertEqual(len(cs),485)
        self.assertEqual(len(d['axioms']),22)
        self.assertEqual(sum(map(len,d['edges'])),5088)
        for c,es in zip(cs,d['edges']):
            for a,b,v in es:
                p,q=cs[a];r,s=cs[b];bit=1<<v
                self.assertEqual((p&s)|(r&q),bit)
                self.assertEqual(c,((p|r)&~bit,(q|s)&~bit))
        reach=set(d['axioms'])
        while True:
            old=len(reach)
            for i,es in enumerate(d['edges']):
                if any(a in reach and b in reach for a,b,_ in es):reach.add(i)
            if len(reach)==old:break
        self.assertIn(cs.index((0,0)),reach)

@unittest.skipUnless(shutil.which('cc'),'C compiler unavailable')
class TestNative(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.p=Path(cls.tmp.name)
        for name in ('verify_states','matrix_dump_all'):
            subprocess.run(['cc','-O3','-Wall','-Wextra','-Werror',str(D/(name+'.c')),'-o',str(cls.p/name)],check=True,timeout=30)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()

    def test_source(self):
        for r in FIX:
            p=self.p/'cert.bin';p.write_bytes(bytes.fromhex(r['certificate_hex']))
            src,meta=emit(r['packet'],r['witness'],p,self.p/'verify_states')
            for k in ('id','value','bytes','sha256','certificate_sha256','verify'):
                self.assertEqual(meta[k],r['manifest'][k])
            self.assertLess(len(src),512*1024)

    def test_corruption(self):
        r=FIX[0];raw=bytes.fromhex(r['certificate_hex'])
        t,k,states=decode(raw)
        q=states[:];q.pop(len(q)//2)
        for data in (raw[:-1],raw+b'\0',encode(q,t,k)[0]):
            p=self.p/'bad.bin';p.write_bytes(data)
            result=subprocess.run([str(self.p/'verify_states'),str(t),str(k),str(p)],capture_output=True,text=True,timeout=20)
            self.assertNotEqual(result.returncode,0)
            self.assertTrue(result.stderr.startswith('invalid:'),result.stderr)

    def test_small_regeneration(self):
        r=next(x for x in FIX if x['id']=='L-meta-123808')
        raw=bytes.fromhex(r['certificate_hex']);t,k,_=decode(raw)
        p=self.p/'dump.txt'
        result=subprocess.run([str(self.p/'matrix_dump_all'),str(p)],input=f'5 5 {k} 1000000 {t}\n',text=True,capture_output=True,timeout=10,check=True)
        self.assertTrue(result.stdout.startswith('none '))
        self.assertEqual(encode(load(p),t,k)[0],raw)

if __name__=='__main__':unittest.main()
