"""Bounded existential search for short RUP runs.

Each learned clause has a well-founded unit-propagation justification DAG.
Ranks are on variables, justified literals must be consistent, and a
known clause must be falsified. Every SAT result is independently replayed.
UNSAT with width/seed restrictions is not a general lower bound.
"""
import argparse
import itertools
import json
from pathlib import Path
import time
from pysat.formula import CNF, IDPool
from pysat.card import CardEnc, EncType
from pysat.solvers import Cadical195
from replay import php, verify
from emit import trace

class Encode:
    def __init__(self,m,h,k,width):
        self.m,self.h,self.k=m,h,k
        self.n=m*h
        self.lits=tuple(range(1,self.n+1))+tuple(range(-self.n,0))
        self.base=php(m,h)
        self.cnf=CNF();self.ids=IDPool()
        for i in range(k):
            c=[self.c(i,l) for l in self.lits]
            if i==k-1:
                for v in c:self.add(-v)
            else:
                self.add(*c)
                self.cnf.extend(CardEnc.atmost(c,width,vpool=self.ids,encoding=EncType.seqcounter).clauses)
                for v in range(1,self.n+1):self.add(-self.c(i,v),-self.c(i,-v))
            self.justify(i)
    def v(self,*key):return self.ids.id(key)
    def c(self,i,l):return self.v("C",i,l)
    def f(self,i,l):return self.v("F",i,l)
    def add(self,*lits):self.cnf.append(list(lits))
    def lt(self,i,a,b):
        a,b=abs(a),abs(b)
        if a==b:return None
        key=("lt",i,a,b)
        old=self.ids.obj2id.get(key)
        if old is not None:return old
        x=self.v(*key)
        # At most n consistent variables are propagated. Binary ranks
        # allow a witness for the most significant differing bit.
        bits=(self.n+1).bit_length()
        ws=[]
        for t in range(bits):
            w=self.v("w",i,a,b,t);ws.append(w)
            self.add(-w,-self.v("rank",i,a,t))
            self.add(-w,self.v("rank",i,b,t))
            for u in range(t+1,bits):
                r,s=self.v("rank",i,a,u),self.v("rank",i,b,u)
                self.add(-w,-r,s);self.add(-w,r,-s)
        self.add(-x,*ws)
        return x
    def dependency(self,i,reason,l,r,member=None):
        cond=[-reason]+([-member] if member is not None else [])
        self.add(*cond,self.f(i,-r))
        lt=self.lt(i,-r,l)
        self.add(*cond,*([lt] if lt is not None else []))
    def justify(self,i):
        for a in range(1,self.n+1):
            self.add(-self.f(i,a),-self.f(i,-a))
        for l in self.lits:
            f=self.f(i,l);assumption=self.c(i,-l)
            self.add(-assumption,f)
            reasons=[assumption]
            for j,d in enumerate(self.base):
                if l not in d:continue
                r=self.v("base",i,l,j);reasons.append(r);self.add(-r,f)
                for a in d:
                    if a!=l:self.dependency(i,r,l,a)
            for j in range(i):
                r=self.v("learned",i,l,j);reasons.append(r)
                self.add(-r,f);self.add(-r,self.c(j,l))
                for a in self.lits:
                    if a!=l:self.dependency(i,r,l,a,self.c(j,a))
            self.add(-f,*reasons)
        conflict=[]
        for j,d in enumerate(self.base):
            r=self.v("conflict_base",i,j);conflict.append(r)
            for l in d:self.add(-r,self.f(i,-l))
        for j in range(i):
            r=self.v("conflict_learned",i,j);conflict.append(r)
            for l in self.lits:self.add(-r,-self.c(j,l),self.f(i,-l))
        self.add(*conflict)
    def pin(self,i,clause):
        for l in self.lits:self.add(self.c(i,l) if l in clause else -self.c(i,l))
    def pin_trace(self,i,proof):
        c=proof[i]
        self.pin(i,c)
        known={-l:0 for l in c}
        steps,conflict=trace(self.base,proof[:i],c)
        for rank,(l,j) in enumerate(steps,1):
            known[l]=rank
            key=("base",i,l,j) if j<len(self.base) else ("learned",i,l,j-len(self.base))
            self.add(self.v(*key))
        for l in self.lits:
            self.add(self.f(i,l) if l in known else -self.f(i,l))
            if l in known:
                for t in range((self.n+1).bit_length()):
                    bit=self.v("rank",i,abs(l),t)
                    self.add(bit if known[l]>>t&1 else -bit)
        key=("conflict_base",i,conflict) if conflict<len(self.base) else ("conflict_learned",i,conflict-len(self.base))
        self.add(self.v(*key))

    def solve(self,budget):
        print("encoding",self.cnf.nv,len(self.cnf.clauses),flush=True)
        t=time.monotonic()
        with Cadical195(bootstrap_with=self.cnf.clauses) as s:
            s.conf_budget(budget)
            result=s.solve_limited()
            print("solver",result,"seconds",round(time.monotonic()-t,3),s.accum_stats(),flush=True)
            if result is not True:return result,None
            model=set(s.get_model())
        proof=[frozenset(l for l in self.lits if self.c(i,l) in model) for i in range(self.k)]
        if not verify(self.base,proof,self.n):raise ValueError("SAT proof failed independent replay")
        return result,proof

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--holes",type=int,default=4)
    p.add_argument("--steps",type=int,required=True)
    p.add_argument("--width",type=int,default=3)
    p.add_argument("--budget",type=int,default=100000)
    p.add_argument("--seed",type=Path)
    p.add_argument("--pin",type=int,default=0)
    p.add_argument("--pin-trace",action="store_true")
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    if not 1<=a.holes<=4 or not 1<=a.steps<=24 or not 1<=a.width<=5:raise ValueError("bounds")
    d=Encode(a.holes+1,a.holes,a.steps,a.width)
    if a.seed:
        seed=[frozenset(c) for c in json.loads(a.seed.read_text())["clauses"]]
        for i,c in enumerate(seed[:a.pin]):
            if a.pin_trace:d.pin_trace(i,seed)
            else:d.pin(i,c)
    result,proof=d.solve(a.budget)
    doc={"pigeons":a.holes+1,"holes":a.holes,"steps":a.steps,"width":a.width,
         "pinned":a.pin,"status":result,"clauses":[sorted(c) for c in proof] if proof else None}
    a.output.write_text(json.dumps(doc,indent=2)+"\n")
if __name__=="__main__":main()
