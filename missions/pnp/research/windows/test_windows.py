"""Offline controls and independent cell-by-cell replay of reported witnesses."""
import json,random,unittest
from pathlib import Path
import block_matrix as b
import crown
import joint_window as j
import sat_window as w
import signed_care as s

HERE=Path(__file__).parent

def replay(rows,gates,out):
    n=len(rows)
    for r in range(n):
        for c in range(n):
            v=[i==r for i in range(n)]+[i==c for i in range(n)]
            for op,a,b in gates:
                assert type(a) is int and type(b) is int and 0<=a<len(v) and 0<=b<len(v)
                assert op in (0,1,2)
                v.append(v[a] and v[b] if op==0 else v[a] or v[b] if op==1 else not v[a])
            assert v[out]==bool(rows[r]>>c&1),(r,c)

class Tests(unittest.TestCase):
    def test_block_constructions(self):
        rng=random.Random(2)
        for n in range(2,9):
            for _ in range(15):
                rows=[rng.randrange(1,1<<n) for _ in range(n)]
                for method in ('row','group','greedy'):
                    gates,out=b.synth(rows,b.cover(rows,list(range(n)),3,method),rng)
                    replay(rows,gates,out)

    def test_local_sat(self):
        p=[0b1010,0b1100];rng=random.Random(11)
        for target in (8,14,5,6):
            sol,info=w.local(p,target,15,4,3,rng)
            self.assertIsNotNone(sol,info)
            self.assertEqual(s.evaluate(p,sol,15)[-1],target)
        sol,info=w.local(p,6,15,1,3,rng)
        self.assertIsNone(sol)
        self.assertEqual(info['status'],'unsat')

    def test_joint_relation_and_replacement(self):
        p=[10,12];rng=random.Random(2);full=15
        sol,info=j.local(p,[9,6,6,9],full,1,3,rng)
        self.assertIsNotNone(sol,info)
        gates,outputs=sol
        vals=s.evaluate(p,gates,full)
        self.assertEqual(vals[outputs[0]]^vals[outputs[1]],6)
        g=[(0,0,1),(1,0,1),(0,2,3)]
        sol,info=j.attempt(p,g,4,full,(2,3),3,rng,allow_not=False)
        self.assertIsNotNone(sol,info)
        self.assertEqual(len(sol[0]),1)
        self.assertEqual(s.evaluate(p,sol[0],full)[sol[1]],8)
        self.assertTrue(all(op!=2 for op,_,_ in sol[0]))

    def test_grid(self):
        rows=[65535^(1<<i) for i in range(16)]
        gates,out=crown.grid()
        self.assertEqual(len(gates),55)
        replay(rows,gates,out)

    def test_replay_preserved_results(self):
        for path in sorted(HERE.glob('*-results.json')):
            d=json.loads(path.read_text())
            if path.name=='crown16-results.json':
                rows=[65535^(1<<i) for i in range(16)]
                self.assertTrue(all(op!=2 for op,_,_ in d['gates']))
            else:rows=d['rows']
            r=d.get('best',d)
            self.assertEqual(r['cost'],len(r['gates']))
            replay(rows,r['gates'],r['output'])

if __name__=='__main__':unittest.main()
