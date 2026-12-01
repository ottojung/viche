"""Minimize the proof DAG within a finite ordinary-resolution clause pool.
Only a complete replayed resolution proof is a positive certificate.
A refusal is not a lower bound for Res(XOR) or unrestricted resolution.
"""
import json,sys,time
from pathlib import Path
from pysat.solvers import Cadical195
from pysat.card import CardEnc,EncType
from pysat.formula import IDPool

def solve(data,bound,conflicts,seed=0):
    cs=[tuple(c) for c in data['clauses']];es=data['edges'];ax=set(data['axioms'])
    n=len(cs);root=cs.index((0,0));pool=IDPool()
    sel=[pool.id(('c',i)) for i in range(n)]
    rank=[[pool.id(('rank',i,j)) for j in range(6)] for i in range(n)]
    cnf=[]
    def new(x):return pool.id(x)
    def add(*c):cnf.append(list(c))
    # Compare unsigned ranks with a recursive less-than encoding.
    # lt(a,b) is true iff rank[a]<rank[b].
    order={}
    def lt(a,b):
        key=(a,b)
        if key in order:return order[key]
        prev=None
        for j,(x,y) in enumerate(zip(rank[a],rank[b])):
            z=new(('lt',a,b,j))
            # z = (~x & y) | ((x == y) & prev).
            # Truth-table encoding, low to high.
            from itertools import product
            for u,v,w in product((0,1),repeat=3):
                if prev is None and w:continue
                expected=(not u and v) or (u==v and w)
                add(x if not u else -x,y if not v else -y,*([prev if not w else -prev] if prev is not None else []),z if expected else -z)
            prev=z
        order[key]=prev
        return prev
    E={}
    for i in range(n):
        if i in ax:
            add(sel[i])
            for r in rank[i]:add(-r)
            continue
        opts=[]
        for a,b,v in es[i]:
            e=new(('edge',i,a,b));E[e]=(i,a,b,v);opts.append(e)
            add(-e,sel[i]);add(-e,sel[a]);add(-e,sel[b])
            if a not in ax:add(-e,lt(a,i))
            if b not in ax:add(-e,lt(b,i))
        add(-sel[i],*opts)
    add(sel[root])
    cnf+=CardEnc.atmost(lits=[sel[i] for i in range(n) if i not in ax],bound=bound-len(ax),vpool=pool,encoding=EncType.seqcounter).clauses
    print('bound',bound,'vars',pool.top,'clauses',len(cnf),'edges',len(E),flush=True)
    st=time.monotonic()
    with Cadical195(bootstrap_with=cnf) as s:
        s.conf_budget(conflicts)
        r=s.solve_limited()
        print('solver',r,'secs',time.monotonic()-st,flush=True)
        if r is not True:return dict(status='unknown' if r is None else 'pool-unsat',bound=bound,seconds=time.monotonic()-st)
        model=set(x for x in s.get_model() if x>0)
    choices={}
    for e,(i,a,b,v) in E.items():
        if e in model:choices.setdefault(i,(a,b,v))
    out=[];done=set();active=set()
    def visit(i):
        if i in done:return
        assert i not in active
        active.add(i)
        if i in ax:hint=None
        else:
            a,b,v=choices[i]
            visit(a);visit(b)
            p,q=cs[a];r,s=cs[b];m=1<<v
            assert ((p&s)|(r&q))==m
            assert cs[i]==((p|r)&~m,(q|s)&~m)
            hint=[out.index(next(x for x in out if x['i']==a)),out.index(next(x for x in out if x['i']==b)),v]
        out.append(dict(i=i,clause=cs[i],hint=hint));active.remove(i);done.add(i)
    visit(root)
    assert len(out)<=bound and len([x for x in out if x['hint'] is None])==len(ax)
    print('PROOF',len(out),flush=True)
    return dict(status='found',bound=bound,proof=out,length=len(out),seconds=time.monotonic()-st)

if __name__=='__main__':
    d=json.load(open('php-pool.json'));b=int(sys.argv[1]);r=solve(d,b,int(sys.argv[2]))
    Path('php-min-'+str(b)+'.json').write_text(json.dumps(r,indent=2)+'\n')
