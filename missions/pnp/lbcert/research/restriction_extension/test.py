import random,unittest
from extend import extract,replay,solve,extend,fixed,masks

class Tests(unittest.TestCase):
    def test_parser_and_full_replay(self):
        src="def witness : Circuit := ⟨[⟨.and, [0, 1]⟩], 2⟩"
        self.assertEqual(len(extract(src,2,8,1)),1)
        self.assertEqual(extract(src,2,14,1),[])
        self.assertEqual(extract(src.replace('[0, 1]','[0, 2]'),2,8,1),[])
        self.assertEqual(extract(src.replace('.and','.xor'),2,8,1),[])
    def test_qualified_and_list_witnesses(self):
        q="def witness : PEqualNP.CircuitLowerBounds.Circuit := ⟨[⟨PEqualNP.CircuitLowerBounds.GateOp.and, [0, 1]⟩], 2⟩"
        l="def gates : List Gate := [⟨.and, [0, 1]⟩]\nlemma h : True := by\n  have C := ⟨gates, 2⟩\n"
        for src in (q,l):
            self.assertEqual(extract(src,2,8,1),[((("and",(0,1)),),2)])
            self.assertEqual(extract(src,2,14,1),[])
        self.assertEqual(extract(l.replace("gates, 2","gates, 0"),2,8,1),[])
        self.assertEqual(extract(l.replace("[0, 1]","[0, 99]"),2,8,1),[])
        self.assertEqual(extract(l.replace("⟨.and","⟨.xor"),2,8,1),[])

    def test_permuted_input_insertion(self):
        # f=(x0 OR x2) AND x1, restricting x2=false gives two-input AND.
        t=(masks(3)[0]|masks(3)[2])&masks(3)[1]
        w=solve(3,t,2,False,8,([('and',(0,1))],2))
        self.assertIsNotNone(w)
        self.assertEqual(replay(3,*w),t)
        self.assertEqual(len(w[0]),2)
    def test_internal_and_partial_fanout(self):
        # Two consumers of x0. Only one must be redirected.
        g=[('and',[0,1]),('or',[0,2]),('and',[4,5])]
        target=replay(4,[('or',[0,3]),('and',[4,1]),('or',[0,2]),('and',[5,6])],7)
        w=extend(4,g,6,target,3,False)
        self.assertIsNotNone(w);self.assertEqual(replay(4,*w),target)
    def test_neutral_and_output(self):
        t=masks(3)[0]&masks(3)[1]&masks(3)[2]
        w=solve(3,t,2,True,8,([('and',[0,1])],2))
        self.assertIsNotNone(w);self.assertEqual(replay(3,*w),t)
    def test_random_lifted_instances(self):
        rng=random.Random(42);count=0
        for _ in range(100):
            gs=[]
            for j in range(4):
                gs.append((rng.choice(('and','or')),rng.sample(range(3+j),2)))
            # Extend source output with a neutral-on-restriction gate.
            t=replay(4,[(op,[a if a<3 else a+1 for a in args]) for op,args in gs]+[('or',[7,3])],8)
            src=replay(3,gs,6)
            w=solve(4,t,3,False,src,(gs,6),seconds=.2)
            self.assertIsNotNone(w);self.assertEqual(replay(4,*w),t);count+=1
        self.assertEqual(count,100)

if __name__=='__main__':unittest.main()
