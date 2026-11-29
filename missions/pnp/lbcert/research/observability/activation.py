"""Global term-cover optimization with shared OR activation costs."""
import argparse
import json
from pathlib import Path
import random
import time
from search import AND,OR,inputs,values,compact,audit
from pysat.card import CardEnc,EncType
from pysat.solvers import Cadical195

def union(seq):
    r=0
    for x in seq:r|=x
    return r

class Problem:
    def __init__(self,d):
        self.d=d;self.n=len(d["rows"]);self.N=2*self.n
        g=[tuple(x) for x in d["gates"]]
        split=next(i for i,x in enumerate(g) if x[0]==AND)
        assert all(x[0]==OR for x in g[:split])
        self.prefix=g[:split]
        self.target=sum(x<<(i*self.n) for i,x in enumerate(d["rows"]))
        self.full=(1<<(self.n*self.n))-1
        w=values(inputs(self.n,self.n),g,self.full)
        assert w[d["out"]]==self.target
        anc=[0]*self.N
        for i,(op,a,b) in enumerate(self.prefix):
            anc.append(anc[a]|anc[b]|(1<<i))
        self.terms=[];idx={}
        for a in range(len(anc)):
            for b in range(a):
                m=w[a]&w[b]
                if m and not m&~self.target:
                    idx[(b,a)]=len(self.terms)
                    self.terms.append((m,anc[a]|anc[b],b,a))
        self.original=[idx[tuple(sorted((a,b)))] for c,a,b in g[split:] if c==AND]
        assert union(self.terms[i][0] for i in self.original)==self.target
        print("prefix",len(self.prefix),"terms",len(self.terms),"original",len(self.original),"cost",self.cost(self.original),flush=True)
    def cost(self,sel):
        return 2*len(sel)+union(self.terms[i][1] for i in sel).bit_count()-1
    def cover(self,sel):
        return union(self.terms[i][0] for i in sel)
    def circuit(self,sel):
        assert self.cover(sel)==self.target
        g=list(self.prefix)
        terms=[]
        for i in sel:
            _,_,a,b=self.terms[i]
            terms.append(self.N+len(g));g.append((AND,a,b))
        out=terms[0]
        for a in terms[1:]:
            g.append((OR,out,a));out=self.N+len(g)-1
        g,out=compact(self.N,g,out)
        assert len(g)<=self.cost(sel)
        assert audit(self.n,self.n,g,out,self.d["rows"])
        return dict(self.d,gates=g,out=out,activation_selected=sel,activation_cost=self.cost(sel))
    def prune(self,sel,rng):
        sel=list(dict.fromkeys(sel));rng.shuffle(sel)
        i=0
        while i<len(sel):
            q=sel[:i]+sel[i+1:]
            if self.cover(q)==self.target:sel=q
            else:i+=1
        return sel
    def greedy(self,keep,rng):
        sel=list(keep);u=self.target&~self.cover(sel)
        active=union(self.terms[i][1] for i in sel)
        power=rng.uniform(.7,1.4)
        while u:
            best=-1;chosen=None
            for i,(m,a,_,_) in enumerate(self.terms):
                gain=(u&m).bit_count()
                if not gain:continue
                cost=2+(a&~active).bit_count()
                score=(gain**power)/cost*(.9+.2*rng.random())
                if score>best:best=score;chosen=i
            if chosen is None:return None
            sel.append(chosen);m,a,_,_=self.terms[chosen];u&=~m;active|=a
        return self.prune(sel,rng)
    def heuristic(self,seconds,rng,out):
        best=list(self.original);walk=best;start=time.monotonic();trials=0
        while time.monotonic()-start<seconds:
            k=min(len(walk),rng.randint(2,10))
            drop=set(rng.sample(walk,k));keep=[i for i in walk if i not in drop]
            q=self.greedy(keep,rng);trials+=1
            if q is None:continue
            c=self.cost(q)
            if c<self.cost(best):
                best=q;print("best cost",c,"trials",trials,flush=True)
                out.write_text(json.dumps(self.circuit(best))+"\n")
            if c<=self.cost(walk)+rng.choice([0,0,1,3]):walk=q
            if rng.random()<.12:walk=best
            if c<=170:break
        print("done trials",trials,"best",self.cost(best),flush=True)
    def sat(self,bound,budget,out):
        # Select term t, charge two gates; activate each OR ancestor once.
        nt=len(self.terms);nr=len(self.prefix)
        offset=nt+nr
        clauses=[];cost=list(range(nt+1,offset+1))
        cover={i:[] for i in range(self.n*self.n) if self.target>>i&1}
        for j,(m,a,_,_) in enumerate(self.terms,1):
            for i in cover:
                if m>>i&1:cover[i].append(j)
            for i in range(nr):
                if a>>i&1:clauses.append([-j,nt+i+1])
            q=offset+j;clauses.extend([[-j,q],[-q,j]]);cost.extend([j,q])
        clauses+=list(cover.values())
        enc=CardEnc.atmost(cost,bound+1,top_id=offset+nt,encoding=EncType.kmtotalizer)
        clauses+=enc.clauses
        print("SAT",bound,enc.nv,len(clauses),flush=True)
        with Cadical195(bootstrap_with=clauses) as s:
            s.set_phases([i+1 for i in self.original])
            s.conf_budget(budget)
            t=time.monotonic();status=s.solve_limited()
            print("status",status,"seconds",time.monotonic()-t,s.accum_stats(),flush=True)
            if status is True:
                selected=[i-1 for i in s.get_model() if 1<=i<=nt]
                assert self.cost(selected)<=bound
                out.write_text(json.dumps(self.circuit(selected))+"\n")
                print("audited gate count",len(json.loads(out.read_text())["gates"]),flush=True)
            return status

def main():
    p=argparse.ArgumentParser()
    p.add_argument("seed",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--seconds",type=int,default=180)
    p.add_argument("--rng",type=int,default=20261129)
    p.add_argument("--sat",type=int);p.add_argument("--budget",type=int,default=10000)
    a=p.parse_args()
    q=Problem(json.loads(a.seed.read_text()))
    if a.sat is None:
        a.out.write_text(json.dumps(q.circuit(q.original))+"\n")
        q.heuristic(a.seconds,random.Random(a.rng),a.out)
    else:q.sat(a.sat,a.budget,a.out)
if __name__=="__main__":main()
