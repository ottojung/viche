import random,unittest,subprocess,tempfile
from pathlib import Path
from search import build, replay, rectangles, shrink, mutate

class TestMatrix(unittest.TestCase):
    def test_native_replay(self):
        with tempfile.TemporaryDirectory() as d:
            exe=Path(d)/"cse"
            subprocess.run(["cc","-O3","-Wall","-Wextra","-Werror",
                            str(Path(__file__).with_name("cse.c")),"-lm","-o",str(exe)],check=True,timeout=30)
            # Two compatible singleton rectangles, with mixed OR clauses.
            p=subprocess.run([str(exe),"1","123"],input="2 1\n1 1\n2 2\n0 1\n",
                             capture_output=True,text=True,check=True,timeout=5)
            line=p.stdout.splitlines()[-1]
            k,*v=map(int,line.split());self.assertEqual(len(v),3*k)
            g=list(zip(v[::3],v[1::3],v[2::3]))
            self.assertEqual(replay(32,g,63+k),1|(1<<33))

    def test_mixed_pair(self):
        rect=[(1,2),(2,1)]
        p=[(0,1)]
        g,out=build(2,rect,p,random.Random(0))
        self.assertEqual(len(g),3)
        self.assertEqual(replay(2,g,out),0b0110)
        self.assertEqual(rectangles(2,g),(rect,p))
    def test_shrink_preserves_union(self):
        rect=[(3,3),(6,3),(2,4)]
        a,_=build(3,rect,[(0,),(1,),(2,)],random.Random(3))
        b=shrink(rect,random.Random(2))
        self.assertLess(sum(x.bit_count()+y.bit_count() for x,y in b),sum(x.bit_count()+y.bit_count() for x,y in rect))
        c,_=build(3,b,[(0,),(1,),(2,)],random.Random(4))
        self.assertEqual(replay(3,a,5+len(a)),replay(3,c,5+len(c)))
    def test_pair_mutation(self):
        rect=[(1,1),(2,2),(4,4)]
        p=[(0,1),(2,)]
        for i in range(20):
            p=mutate(rect,p,random.Random(i))
            g,out=build(3,rect,p,random.Random(i))
            self.assertEqual(replay(3,g,out),0b100010001)

if __name__=='__main__':unittest.main()
