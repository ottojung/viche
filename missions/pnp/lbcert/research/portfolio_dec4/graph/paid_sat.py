"""Constructive exact-size search; SAT refusals are not proof certificates."""
import json,random,time,sys
from pathlib import Path
from pysat.solvers import Cadical195
from pysat.card import CardEnc,EncType
from general_core import full,masks,active,atomic
from general_bounds import decreases

def replay(n,gates):
    ws=list(masks(n));f=full(n)
    for op,a,b in gates:
        assert 0<=a<len(ws) and 0<=b<len(ws)
        ws.append(ws[a]&ws[b] if op=='and' else ws[a]|ws[b] if op=='or' else ws[a]^f)
    return ws[-1]

def solve(t,n,k,not_count=None,seconds=45,seed=1):
    st=time.monotonic();nv=0;clauses=[]
    def new():
        nonlocal nv
        nv+=1;return nv
    def one(xs):
        nonlocal nv
        enc=CardEnc.equals(xs,1,top_id=nv,encoding=EncType.seqcounter)
        nv=max(nv,enc.nv);clauses.extend(enc.clauses)
    gates=[];readers=[[] for _ in range(n+k)];ns=[]
    for i in range(k):
        a=[new() for _ in range(n+i)];b=[new() for _ in range(n+i)]
        ops=[new() for _ in range(3)];ns.append(ops[2])
        one(a);one(b);one(ops)
        for j in range(n+i):
            readers[j]+=[a[j],b[j]]
            clauses.append([-ops[2],-a[j],b[j]])
            for l in range(j+1):
                # Binary gates use strictly ordered distinct operands.
                clauses.append([ops[2],-a[j],-b[l]])
        gates.append((a,b,ops))
    for i in list(active(t,n))+list(range(n,n+k-1)):
        clauses.append(readers[i])
    if not_count is not None:
        enc=CardEnc.equals(ns,not_count,top_id=nv,encoding=EncType.seqcounter);nv=max(nv,enc.nv);clauses.extend(enc.clauses)
    else:
        count=decreases(t,n)[1]
        if count:
            enc=CardEnc.atleast(ns,count,top_id=nv,encoding=EncType.seqcounter);nv=max(nv,enc.nv);clauses.extend(enc.clauses)
    def row(r):
        ws=[bool(r>>i&1) for i in range(n)]+[new() for _ in range(k)]
        out=[]
        def add(*ls):
            if not any(l is True for l in ls):out.append([l for l in ls if l is not False])
        def neg(x):return not x if type(x) is bool else -x
        for i,(a,b,ops) in enumerate(gates):
            x,y,z=new(),new(),ws[n+i]
            for sel in (a,b):
                w=x if sel is a else y
                for j,v in enumerate(sel):
                    add(-v,-w,ws[j]);add(-v,w,neg(ws[j]))
            u,v,q=ops
            add(-u,-z,x);add(-u,-z,y);add(-u,z,-x,-y)
            add(-v,z,-x);add(-v,z,-y);add(-v,-z,x,y)
            add(-q,-z,-x);add(-q,z,x)
        out.append([ws[-1] if t>>r&1 else -ws[-1]])
        return out
    rng=random.Random(seed);rs=list(range(1<<n));rng.shuffle(rs)
    # Counterexample-guided strengthening, no model used before full replay.
    sample=set(rs[:16])
    for r in sample:clauses.extend(row(r))
    rounds=0
    with Cadical195(bootstrap_with=clauses) as s:
        while time.monotonic()-st<seconds:
            s.conf_budget(40000)
            res=s.solve_limited()
            if res is None:continue
            if res is False:return dict(status='solver_unsat',rows=len(sample),rounds=rounds,seconds=time.monotonic()-st)
            model=set(s.get_model());w=[]
            for a,b,ops in gates:
                w.append((('and','or','not')[next(j for j,v in enumerate(ops) if v in model)],next(j for j,v in enumerate(a) if v in model),next(j for j,v in enumerate(b) if v in model)))
            actual=replay(n,w);rounds+=1
            if actual==t:return dict(status='witness',gates=w,rows=len(sample),rounds=rounds,seconds=time.monotonic()-st)
            bad=[r for r in rs if (actual^t)>>r&1]
            assert not sample.intersection(bad)
            for r in bad[:12]:s.append_formula(row(r));sample.add(r)
    return dict(status='budget',rows=len(sample),rounds=rounds,seconds=time.monotonic()-st)

def main():
    d=json.load(open('general-bounds.json'))['rows'];d=sorted(d,key=lambda r:r['upper_hub']-r['contract'])
    out=[]
    for r in d[:3]:
        for k in (r['upper_hub'],r['contract']):
            a=solve(r['table'],6,k,not_count=2,seconds=45,seed=r['table'])
            print(r['id'],k,a,flush=True)
            if a['status']=='witness':assert replay(6,a['gates'])==r['table']
            out.append(dict(id=r['id'],table=r['table'],k=k,**a));atomic('paid-sat.json',out)

if __name__=='__main__':main()
