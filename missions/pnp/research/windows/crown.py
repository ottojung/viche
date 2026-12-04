"""Reproduce the published 55-gate grid upper bound, then monotone joint search."""
import random,json
from pathlib import Path
import signed_care as s
import joint_window as j

def grid():
    n=16;g=[]
    def add(op,a,b):
        i=2*n+len(g);g.append((op,a,b));return i
    def ored(xs):
        z=xs[0]
        for x in xs[1:]:z=add(1,z,x)
        return z
    def two(xs):
        a,b,c,d=xs
        return ored([add(0,a,b),add(0,c,d),add(0,add(1,a,b),add(1,c,d))])
    v=[add(1,i,i+n) for i in range(n)]
    r=[ored(v[4*i:4*i+4]) for i in range(4)]
    c=[ored(v[i::4]) for i in range(4)]
    o=add(1,two(r),two(c))
    assert len(g)==55
    return g,o

def main():
    n=16;full=(1<<(n*n))-1
    t=sum((i!=k)<<(i*n+k) for i in range(n) for k in range(n))
    seed=grid();assert s.evaluate(s.matrix_inputs(n),seed[0],full)[seed[1]]==t
    j.run(s.matrix_inputs(n),seed,full,240,random.Random(63),Path('crown16-results.json'),6,False)
    d=json.load(open('crown16-results.json'));assert all(op!=2 for op,a,b in d['gates'])
    assert s.evaluate(s.matrix_inputs(n),d['gates'],full)[d['output']]==t
    print('verified',d['cost'],flush=True)
if __name__=='__main__':main()
