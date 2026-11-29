"""Experimental exact monotone DAG synthesis with separate operand selectors.

SAT is an untrusted witness generator. Timeout/UNSAT is not a Lean certificate.
"""
import json
import sys
import threading
from itertools import combinations
from pathlib import Path
from pysat.formula import CNF, IDPool
from pysat.card import CardEnc, EncType
from pysat.solvers import Minisat22
from run import evaluate, truth

def instance(edges,k):
    t=truth(edges)
    rows=sorted({(1<<a)|(1<<b) for a,b in edges} |
        {r for r in range(256) if not t>>r&1 and all(t>>(r|1<<i)&1 for i in range(8) if not r>>i&1)})
    pool=IDPool(); cnf=CNF(); A=[]; B=[]; O=[]; V=[]
    for i in range(k):
        m=8+i
        a=[pool.id(("a",i,j)) for j in range(m)]
        b=[pool.id(("b",i,j)) for j in range(m)]
        o=pool.id(("or",i))
        A.append(a); B.append(b); O.append(o)
        for s in (a,b):
            cnf.extend(CardEnc.equals(s,bound=1,vpool=pool,encoding=EncType.seqcounter).clauses)
        for x in range(m):
            for y in range(x+1):
                cnf.append([-a[x],-b[y]])
        v={}
        for r in rows:
            l=pool.id(("l",i,r)); h=pool.id(("h",i,r)); z=pool.id(("v",i,r)); v[r]=z
            for s,w in ((a,l),(b,h)):
                for j,sel in enumerate(s):
                    if j<8:cnf.append([-sel,w if r>>j&1 else -w])
                    else:
                        p=V[j-8][r]
                        cnf.extend([[-sel,-w,p],[-sel,w,-p]])
            # OR when o, AND otherwise.
            cnf.extend([[-o,-l,z],[-o,-h,z],[-o,l,h,-z],
                        [o,l,-z],[o,h,-z],[o,-l,-h,z]])
        V.append(v)
    for r in rows:cnf.append([V[-1][r] if t>>r&1 else -V[-1][r]])
    # Exact k gates may include dead gates. No requirement of all-gates-use:
    # at-most-k witness remains discoverable without padding restrictions.
    return cnf,A,B,O

def solve(edges,k,seconds):
    cnf,A,B,O=instance(edges,k)
    with Minisat22(bootstrap_with=cnf) as s:
        timer=threading.Timer(seconds,s.interrupt);timer.start()
        try:
            ans=s.solve_limited(expect_interrupt=True)
            if ans is not True:return ans,None
            m=set(s.get_model())
        finally:timer.cancel();timer.join()
    g=[(next(j for j,x in enumerate(a) if x in m),
        next(j for j,x in enumerate(b) if x in m),int(o in m)) for a,b,o in zip(A,B,O)]
    if evaluate(g)!=truth(edges):raise ValueError("SAT witness failed full audit")
    return True,g

def main():
    import argparse,time
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("targets",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--seconds",type=int,default=20);p.add_argument("--limit",type=int,default=12)
    a=p.parse_args(); rows=json.loads(a.targets.read_text())
    rows=sorted(rows,key=lambda r:(r["greedy"]-r["floor"]-1,r["greedy"],r["id"]))
    found=[]
    for r in rows[:a.limit]:
        k=r["floor"]+1
        start=time.monotonic(); ans,g=solve(r["edges"],k,a.seconds)
        print(r["id"],"cap",k,"status",ans,"elapsed",round(time.monotonic()-start,2),flush=True)
        if g:found.append({**r,"gates":g})
        a.out.write_text(json.dumps(found,indent=2)+"\n")

if __name__=="__main__":main()
