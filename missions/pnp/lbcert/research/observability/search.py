"""Promise-domain observability-don't-care DAG resynthesis.

No lower-bound claims. Each proposed rewrite is checked against the entire
promise domain, and every strict improvement is independently replayed.
"""
import argparse
import json
from pathlib import Path
import random
import time

AND,OR,NOT=0,1,2
def op(code,a,b,full):
    if code==AND:return a&b
    if code==OR:return a|b
    if code==NOT:return full^a
    raise ValueError("unknown opcode")

def inputs(n,m):
    return [((1<<m)-1)<<(i*m) for i in range(n)]+[
        sum(1<<(i*m+j) for i in range(n)) for j in range(m)]

def values(base,gates,full,toggle=None):
    w=list(base);n=len(w)
    for k,(c,a,b) in enumerate(gates,n):
        if not (0<=a<k and 0<=b<k):raise ValueError("invalid topological edge")
        v=op(c,w[a],w[b],full)
        w.append(v^full if k==toggle else v)
    return w

def audit(n,m,gates,out,rows):
    """Independent per-assignment replay; no bitset care implementation."""
    for i in range(n):
        for j in range(m):
            w=[k==i for k in range(n)]+[k==j for k in range(m)]
            for c,a,b in gates:
                if not (0<=a<len(w) and 0<=b<len(w)):return False
                if c==AND:w.append(w[a] and w[b])
                elif c==OR:w.append(w[a] or w[b])
                elif c==NOT:w.append(not w[a])
                else:return False
            if not 0<=out<len(w) or w[out]!=bool(rows[i]>>j&1):return False
    return True

def compact(n,gates,out,cut=None,replacement=None):
    """Topologically reorder reachable nodes and remove dead gates.

    A replacement can be an existing wire or a new gate using wires outside
    the cut's descendant cone. Structural hashing is applied after rewriting.
    """
    mapping={i:i for i in range(n)}
    active=set()
    result=[];memo={}
    def visit(i):
        if i in mapping:return mapping[i]
        if i in active:raise ValueError("cyclic rewrite")
        active.add(i)
        if i==cut and type(replacement) is int:
            r=visit(replacement)
        else:
            c,a,b=replacement if i==cut else gates[i-n]
            a=visit(a);b=visit(b) if c!=NOT else a
            if c!=NOT:
                a,b=sorted((a,b))
            if c!=NOT and a==b:r=a
            else:
                key=(c,a,b)
                if key not in memo:
                    memo[key]=n+len(result);result.append(key)
                r=memo[key]
        active.remove(i);mapping[i]=r
        return r
    o=visit(out)
    return result,o

class Search:
    def __init__(self,n,m,rows,rng,allow_not):
        self.n,self.m=n,m;self.N=n+m;self.rows=rows
        self.base=inputs(n,m);self.full=(1<<(n*m))-1
        self.target=sum(x<<(i*m) for i,x in enumerate(rows))
        self.rng=rng;self.allow_not=allow_not;self.probes=0;self.rewrites=0
    def ancestors(self,gates):
        a=[0]*self.N
        for i,(c,x,y) in enumerate(gates,self.N):
            a.append(a[x]|a[y]|(1<<(i-self.N)))
        return a
    def cut_live(self,gates,out,cut):
        n=self.N;live=0;stack=[out]
        while stack:
            i=stack.pop()
            if i<n or i==cut:continue
            bit=1<<(i-n)
            if live&bit:continue
            live|=bit
            c,a,b=gates[i-n];stack.append(a)
            if c!=NOT:stack.append(b)
        return live
    def candidates(self,gates,out,w,anc,cut,neutral):
        n=self.N;full=self.full
        bit=1<<(cut-n)
        # A candidate wire must not depend on the cut.
        pool=[i for i,a in enumerate(anc) if not a&bit]
        care=values(self.base,gates,full,cut)[out]^self.target
        yes=w[cut]&care;no=care^yes
        live=self.cut_live(gates,out,cut)
        cost=len(gates)
        choices=[];best=cost+1 if neutral else cost
        def consider(repl,extra):
            nonlocal best,choices
            self.probes+=1
            c=(live|extra).bit_count()
            if c>cost or (c==cost and not neutral):return
            if c<best:best=c;choices=[]
            if c==best:choices.append(repl)
        for a in pool:
            if (w[a]&care)==yes:consider(a,anc[a])
            if self.allow_not and ((full^w[a])&care)==yes:
                if (NOT,a,a)!=gates[cut-n]:consider((NOT,a,a),anc[a]|bit)
        # Use exact directional filters for binary resynthesis. On the care
        # domain AND operands must each cover all required ones; OR operands
        # must each avoid all required zeroes.
        if best<=live.bit_count():return choices
        for c in (AND,OR):
            if c==AND:
                good=[a for a in pool if w[a]&yes==yes]
            else:
                good=[a for a in pool if not w[a]&no]
            for j,a in enumerate(good):
                added=live|anc[a]|bit
                if added.bit_count()>best:continue
                for b in good[:j]:
                    if (c,min(a,b),max(a,b))==gates[cut-n]:continue
                    if (added|anc[b]).bit_count()>best:continue
                    if c==AND:
                        valid=not (w[a]&w[b]&no)
                    else:
                        valid=((w[a]|w[b])&yes)==yes
                    if valid:consider((c,a,b),anc[a]|anc[b]|bit)
        return choices
    def step(self,gates,out,neutral,deadline):
        w=values(self.base,gates,self.full);assert w[out]==self.target
        anc=self.ancestors(gates)
        order=list(range(self.N,self.N+len(gates)));self.rng.shuffle(order)
        for cut in order:
            if time.monotonic()>=deadline:return None
            choices=self.candidates(gates,out,w,anc,cut,neutral)
            if not choices:continue
            self.rng.shuffle(choices)
            for repl in choices[:20]:
                q,o=compact(self.N,gates,out,cut,repl)
                if len(q)>len(gates) or (len(q)==len(gates) and not neutral):continue
                if q==gates and o==out:continue
                if values(self.base,q,self.full)[o]!=self.target:raise ValueError("invalid ODC rewrite")
                self.rewrites+=1
                return q,o
        return None
    def optimize(self,gates,out,seconds):
        best=compact(self.N,gates,out);walk=best
        assert audit(self.n,self.m,*best,self.rows)
        print("start",len(best[0]),flush=True)
        deadline=time.monotonic()+seconds;stale=0;passes=0
        while time.monotonic()<deadline:
            q=self.step(*walk,stale>0,deadline);passes+=1
            if q is None:
                stale+=1
                if stale>1:walk=best
                continue
            walk=q
            if len(q[0])<len(best[0]):
                assert audit(self.n,self.m,*q,self.rows)
                best=q;stale=0
                print("best",len(q[0]),"passes",passes,"rewrites",self.rewrites,flush=True)
                yield q
            else:
                stale+=1
                if stale>20 and self.rng.random()<.2:walk=best;stale=0
        print("done",len(best[0]),"passes",passes,"rewrites",self.rewrites,"probes",self.probes,flush=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("seed",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--seconds",type=int,default=120)
    p.add_argument("--rng",type=int,default=20261129)
    p.add_argument("--not-gates",action="store_true")
    a=p.parse_args()
    if not 1<=a.seconds<=600:raise ValueError("bounded runtime")
    d=json.loads(a.seed.read_text());rows=d["rows"];n=len(rows);m=d.get("columns",n)
    g,o=[tuple(x) for x in d["gates"]],d["out"]
    search=Search(n,m,rows,random.Random(a.rng),a.not_gates)
    a.output.write_text(json.dumps(dict(d,gates=g,out=o))+"\n")
    for g,o in search.optimize(g,o,a.seconds):
        a.output.write_text(json.dumps(dict(d,gates=g,out=o))+"\n")
if __name__=="__main__":main()
