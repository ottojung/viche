"""Monotone DAG SAT search with canonical ready-gate ordering.
Positive witnesses only; SAT/UNSAT in this exact-live encoding is not a
formal circuit lower bound. Every model is replayed on all input rows."""
import argparse, collections, itertools, json, threading, time
from pathlib import Path
from pysat.formula import IDPool
from pysat.card import CardEnc,EncType
from pysat.solvers import Solver
from missions.pnp.lbcert.generators.hcsreuse import gen

def boundary(n,t):
    return [r for r in range(1<<n)
            if (t>>r&1 and all(not(t>>(r^(1<<i))&1) for i in range(n) if r>>i&1))
            or (not(t>>r&1) and all(t>>(r|1<<i)&1 for i in range(n) if not r>>i&1))]
def active(n,t):
    return [i for i in range(n) if any((t>>r^t>>(r^(1<<i)))&1 for r in range(1<<n))]
def instance(n,t,k,canonical=True,unique=True):
    rows=boundary(n,t);pool=IDPool();clauses=[];A=[];B=[];O=[];V=[];read=[[] for _ in range(n+k)]
    v=pool.id
    def one(xs):clauses.extend(CardEnc.equals(xs,1,vpool=pool,encoding=EncType.seqcounter).clauses)
    def add(*ls):
        if not any(x is True for x in ls):clauses.append([x for x in ls if x is not False])
    def neg(x):return not x if type(x) is bool else -x
    for i in range(k):
        a=[v(("a",i,j)) for j in range(n+i)]
        b=[v(("b",i,j)) for j in range(n+i)]
        o=v(("or",i));A.append(a);B.append(b);O.append(o)
        one(a);one(b)
        for x in range(n+i):
            read[x]+=[a[x],b[x]]
            for y in range(x+1):clauses.append([-a[x],-b[y]])
        w=[v(("wire",i,r)) for r in rows];V.append(w)
        for z,r in enumerate(rows):
            u=v(("aval",i,r));h=v(("bval",i,r));q=w[z]
            for opts,lit in ((a,u),(b,h)):
                for j,s in enumerate(opts):
                    p=bool(r>>j&1) if j<n else V[j-n][z]
                    add(-s,-lit,p);add(-s,lit,neg(p))
            clauses.extend([[-o,-u,q],[-o,-h,q],[-o,u,h,-q],
                            [o,u,-q],[o,h,-q],[o,-u,-h,q]])
        # Explicit comparable-row consequences propagate early.
        for x,r in enumerate(rows):
            for y,s in enumerate(rows):
                if x!=y and r&s==r:clauses.append([-w[x],w[y]])
        if unique:
            clauses.append(w);clauses.append([-x for x in w])
            for j in range(n):
                clauses.append([w[z] if not(r>>j&1) else -w[z] for z,r in enumerate(rows)])
            for j in range(i):
                ds=[]
                for z,r in enumerate(rows):
                    x,y=w[z],V[j][z];d=v(("diff",i,j,r));ds.append(d)
                    clauses.extend([[-d,x,y],[-d,-x,-y],[d,x,-y],[d,-x,y]])
                clauses.append(ds)
        if canonical and i:
            a0,b0,o0=A[i-1],B[i-1],O[i-1]
            # Canonical Kahn traversal: select smallest ready key (b,a,op).
            # Newly-ready gates have a strictly larger latest predecessor.
            for x in range(len(b0)):
                for y in range(x):
                    clauses.append([-b0[x],-b[y]])
                for u in range(x):
                    for z in range(u):
                        clauses.append([-b0[x],-b[x],-a0[u],-a[z]])
                    clauses.append([-b0[x],-b[x],-a0[u],-a[u],-o0,o])
    for j in active(n,t)+list(range(n,n+k-1)):clauses.append(read[j])
    for z,r in enumerate(rows):clauses.append([V[-1][z] if t>>r&1 else -V[-1][z]])
    return clauses,A,B,O,rows,pool.top

def solve(n,t,k,seconds,canonical=True,unique=True,solver="glucose42"):
    st=time.monotonic();clauses,A,B,O,rows,nv=instance(n,t,k,canonical,unique)
    with Solver(name=solver,bootstrap_with=clauses) as s:
        timer=threading.Timer(max(.01,seconds-(time.monotonic()-st)),s.interrupt);timer.start()
        try:
            ans=s.solve_limited(expect_interrupt=True)
            stats=s.accum_stats();m=set(s.get_model()) if ans is True else set()
        finally:timer.cancel();timer.join()
    q=None
    if ans is True:
        g=[("or" if o in m else "and",[next(j for j,x in enumerate(a) if x in m),next(j for j,x in enumerate(b) if x in m)]) for a,b,o in zip(A,B,O)]
        q=(g,n+k-1);assert gen.valid((n,t,k),q)
    return dict(status="SAT" if ans is True else "UNSAT" if ans is False else "budget",
                solution=q,seconds=time.monotonic()-st,rows=len(rows),vars=nv,clauses=len(clauses),stats=stats)

def controls():
    n=3;full=(1<<(1<<n))-1;roots=frozenset(gen.input_masks(n))
    minima={x:0 for x in roots};states={roots}
    for k in range(1,6):
        nxt=set()
        for wires in states:
            for a,b in itertools.combinations(wires,2):
                for z in (a&b,a|b):
                    if z not in wires:
                        minima.setdefault(z,k);nxt.add(wires|{z})
        states=nxt
    count=0
    for t,k in sorted(minima.items()):
        if k==0 or t in (0,full):continue
        assert len(active(n,t))<=3
        r=solve(n,t,k,2)
        assert r["status"]=="SAT",(t,k,r)
        if k>1:
            q=solve(n,t,k-1,2)
            assert q["status"]=="UNSAT",(t,k,q)
        count+=1
    print("exact three-input monotone controls",count,flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("--test",action="store_true");p.add_argument("--seconds",type=float,default=60);p.add_argument("--baseline",action="store_true");a=p.parse_args()
    if a.test:controls();return
    root=Path("/var/lib/lubko/wd/viche/missions/pnp/lbcert/research")
    rows=json.loads((root/"live_signal/paid-results.json").read_text())
    out=[]
    for row in rows:
        if row["id"] not in ("L-meta-79820","L-meta-79856"):continue
        n,t=row["n"],row["table"]
        for k in range(row["upper"]-1,row["upper"]-4,-1):
            r=solve(n,t,k,a.seconds,not a.baseline,not a.baseline)
            result=dict(id=row["id"],table=t,k=k,canonical=not a.baseline,**r);out.append(result)
            Path("canonical-baseline.json" if a.baseline else "canonical-results.json").write_text(json.dumps(out,indent=2)+"\n")
            print(row["id"],k,r["status"],r["rows"],round(r["seconds"],2),r["stats"],flush=True)
if __name__=="__main__":main()
