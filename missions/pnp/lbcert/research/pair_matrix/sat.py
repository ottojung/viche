"""Bounded two-output synthesis on one-row/one-column promises.

SAT models are audited independently; a budget exhaustion is UNKNOWN.
Optional live-gate restrictions are for witness search, not a formal LB.
"""
import argparse
import json
import time
from pathlib import Path
from pysat.formula import CNF, IDPool
from pysat.card import CardEnc, EncType
from pysat.solvers import Cadical195


def inputs(n):
    return [sum(1 << (i*n+j) for j in range(n)) for i in range(n)] + [
        sum(1 << (i*n+j) for i in range(n)) for j in range(n)]


def replay(n, gates, outputs):
    w = inputs(n)
    for op,a,b in gates:
        if op not in (0,1) or not 0 <= a < len(w) or not 0 <= b < len(w):
            raise ValueError("invalid circuit gate")
        w.append(w[a] | w[b] if op else w[a] & w[b])
    if len(outputs) != 2 or any(not 0 <= i < len(w) for i in outputs):
        raise ValueError("invalid outputs")
    return tuple(w[i] for i in outputs)


class Encoding:
    def __init__(self, n, k, mask, live=False):
        self.n,self.k,self.mask=n,k,mask
        self.cnf,self.ids=CNF(),IDPool()
        self.raw=inputs(n)
        self.full=(1<<(n*n))-1
        if not 0 <= mask <= self.full: raise ValueError("mask")
        self.src={}
        for g in range(k):
            m=2*n+g
            self.src[g]=[[self.v("sel",g,j,i) for i in range(m)] for j in range(2)]
            for ss in self.src[g]: self.one(ss)
            for a in range(m):
                for b in range(a):
                    self.add(-self.src[g][0][a],-self.src[g][1][b])
            if live:
                for a in range(m):self.add(-self.src[g][0][a],-self.src[g][1][a])
            for r in range(n*n):
                x,y,z,o=(self.v("read",g,0,r),self.v("read",g,1,r),
                         self.v("wire",m,r),self.v("or",g))
                for j,q in enumerate((x,y)):
                    for i,s in enumerate(self.src[g][j]):
                        if i<2*n:self.add(-s,q if self.raw[i]>>r&1 else -q)
                        else:
                            w=self.v("wire",i,r)
                            self.add(-s,-q,w);self.add(-s,q,-w)
                # OR when o, AND otherwise.
                self.add(-o,-x,z);self.add(-o,-y,z);self.add(-o,x,y,-z)
                self.add(o,x,-z);self.add(o,y,-z);self.add(o,-x,-y,z)
        m=2*n+k
        self.out=[[self.v("out",j,i) for i in range(m)] for j in range(2)]
        for j,goal in enumerate((mask,self.full^mask)):
            self.one(self.out[j])
            for i,s in enumerate(self.out[j]):
                if i<2*n:
                    if self.raw[i]!=goal:self.add(-s)
                else:
                    for r in range(n*n):
                        z=self.v("wire",i,r)
                        self.add(-s,z if goal>>r&1 else -z)
        if live:
            for g in range(k):
                i=2*n+g
                use=[self.out[j][i] for j in range(2)]
                use.extend(self.src[h][j][i] for h in range(g+1,k) for j in range(2))
                self.add(*use)

    def v(self,*x):return self.ids.id(x)
    def add(self,*x):self.cnf.append(list(x))
    def one(self,x):
        self.cnf.extend(CardEnc.equals(x,1,vpool=self.ids,encoding=EncType.seqcounter).clauses)

    def solve(self,budget):
        t=time.monotonic()
        with Cadical195(bootstrap_with=self.cnf.clauses) as s:
            s.conf_budget(budget)
            status=s.solve_limited()
            stats=s.accum_stats()
            result=None
            if status:
                model=set(s.get_model())
                gates=[]
                for g in range(self.k):
                    a,b=(next(i for i,x in enumerate(ss) if x in model) for ss in self.src[g])
                    gates.append((int(self.v("or",g) in model),a,b))
                outs=[next(i for i,x in enumerate(ss) if x in model) for ss in self.out]
                if replay(self.n,gates,outs)!=(self.mask,self.full^self.mask):
                    raise ValueError("model replay disagrees")
                result={"gates":gates,"outputs":outs}
        return dict(status=status,seconds=round(time.monotonic()-t,3),stats=stats,
                    n=self.n,k=self.k,mask=self.mask,**(result or {}))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--n",type=int,default=4)
    p.add_argument("--mask",type=int,required=True)
    p.add_argument("--gates",type=int,required=True)
    p.add_argument("--budget",type=int,default=100000)
    p.add_argument("--live",action="store_true")
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    if not 2<=a.n<=5 or not 0<=a.gates<=30:raise ValueError("bounds")
    enc=Encoding(a.n,a.gates,a.mask,a.live)
    print("encoding",enc.cnf.nv,len(enc.cnf.clauses),flush=True)
    r=enc.solve(a.budget)
    print(json.dumps(r),flush=True)
    if a.output:a.output.write_text(json.dumps(r,indent=2)+"\n")


if __name__=="__main__":main()
