"""Exact local deletion/rewire SAT repair for one-hot promise circuits.

The fixed edit-radius topology is a constructive search restriction; UNSAT
does not exclude arbitrary circuits. Replay every SAT witness on all cells.
"""
import argparse, itertools, json, random, threading, time
from pathlib import Path
from pysat.formula import IDPool
from pysat.card import CardEnc,EncType
from pysat.solvers import Solver
from missions.pnp.lbcert.generators.promise import gen

def normalize(n,g,out,rng):
    # Random valid topological ordering, with the live output last.
    rem={i:i for i in range(n)};remaining=set(range(n,n+len(g)));q=[]
    while remaining:
        ready=sorted(i for i in remaining if all(a in rem for a in g[i-n][1]))
        assert ready
        j=rng.choice(ready);op,args=g[j-n];rem[j]=n+len(q)
        q.append((op,[rem[a] for a in args]));remaining.remove(j)
    return q,rem[out]

def instance(p,seed,drop,radius):
    n,rows,t=gen.domain(p);g,out=seed;k=len(g)-1
    assert out==n+len(g)-1 and 0<=drop<len(g)
    rem={i:i for i in range(n)}
    for i in range(len(g)):
        if i!=drop:rem[n+i]=n+i-(i>drop)
    old=[];missing=0
    for i,(op,args) in enumerate(g):
        if i==drop:continue
        if any(j not in rem for j in args):old.append(None);missing+=1;continue
        args=[rem[j] for j in args]
        if op=="not":a=b=args[0]
        elif len(args)==2:a,b=sorted(args)
        else:old.append(None);missing+=1;continue
        old.append((op,a,b))
    if missing>radius:return None
    pool=IDPool();v=pool.id;clauses=[];A=[];B=[];O=[];V=[];matches=[]
    def one(xs):clauses.extend(CardEnc.equals(xs,1,vpool=pool,encoding=EncType.seqcounter).clauses)
    def add(*ls):
        if not any(x is True for x in ls):clauses.append([x for x in ls if x is not False])
    def neg(x):return not x if type(x) is bool else -x
    for i in range(k):
        a=[v(("a",i,j)) for j in range(n+i)];b=[v(("b",i,j)) for j in range(n+i)]
        ops=[v(("op",i,j)) for j in range(3)]
        A.append(a);B.append(b);O.append(ops);one(a);one(b);one(ops)
        for j in range(n+i):
            clauses.append([-ops[2],-a[j],b[j]])
            for l in range(j+1):clauses.append([ops[2],-a[j],-b[l]])
        if old[i]:
            op,x,y=old[i];m=v(("match",i));matches.append(m)
            clauses.extend([[-m,a[x]],[-m,b[y]],[-m,ops[("and","or","not").index(op)]]])
        w=[v(("wire",i,j)) for j in range(len(rows))];V.append(w)
        for j,r in enumerate(rows):
            x,y=v(("aval",i,j)),v(("bval",i,j));z=w[j]
            for sels,lit in ((a,x),(b,y)):
                for ix,s in enumerate(sels):
                    val=bool(r>>ix&1) if ix<n else V[ix-n][j]
                    add(-s,-lit,val);add(-s,lit,neg(val))
            u,o,q=ops
            clauses.extend([[-u,-z,x],[-u,-z,y],[-u,z,-x,-y],
                            [-o,z,-x],[-o,z,-y],[-o,-z,x,y],
                            [-q,-z,-x],[-q,z,x]])
    for j in range(len(rows)):clauses.append([V[-1][j] if t>>j&1 else -V[-1][j]])
    required=k-radius
    if required>0:clauses.extend(CardEnc.atleast(matches,required,vpool=pool,encoding=EncType.seqcounter).clauses)
    return clauses,A,B,O,missing,pool.top

def solve(p,seed,drop,radius,seconds):
    st=time.monotonic();q=instance(p,seed,drop,radius)
    if q is None:return {"status":"radius_too_small"}
    clauses,A,B,O,missing,nv=q
    with Solver(name="glucose42",bootstrap_with=clauses) as s:
        timer=threading.Timer(max(.02,seconds-(time.monotonic()-st)),s.interrupt);timer.start()
        try:
            ans=s.solve_limited(expect_interrupt=True);m=set(s.get_model()) if ans is True else set();stats=s.accum_stats()
        finally:timer.cancel();timer.join()
    res=None
    if ans is True:
        n,rows,t=gen.domain(p)
        g=[]
        for a,b,ops in zip(A,B,O):
            op=("and","or","not")[next(i for i,v in enumerate(ops) if v in m)]
            x=next(j for j,v in enumerate(a) if v in m);y=next(j for j,v in enumerate(b) if v in m)
            g.append((op,[x] if op=="not" else [x,y]))
        res=(g,n+len(g)-1);assert gen.valid(p,res)
        res=gen.compact(p,*res);assert gen.valid(p,res)
    return dict(status="SAT" if ans is True else "UNSAT" if ans is False else "budget",
        solution=res,seconds=time.monotonic()-st,clauses=len(clauses),vars=nv,missing=missing,stats=stats)

def test():
    # A deliberately redundant seed on 3x3: final AND is an identity on
    # the promise; a known smaller circuit is reachable after deletion.
    p=("matrix",3,3,3,1,"FanInTwo")
    g=[("and",[0,3]),("or",[0,1]),("and",[6,7])]
    seed=(g,8);assert gen.valid(p,seed)
    r=solve(p,seed,1,2,3);assert r["status"]=="SAT",r
    assert len(r["solution"][0])<=2 and gen.valid(p,r["solution"])
    print("known deletion control passed",flush=True)

def main():
    a=argparse.ArgumentParser();a.add_argument("--test",action="store_true");a.add_argument("--seconds",type=float,default=22);a.add_argument("--total",type=float,default=390);a=a.parse_args()
    if a.test:test();return
    src=json.load(open("matrix-seed.json"));p=src["problem"];n,rows,t=gen.domain(p)
    seed=src["solution"];assert gen.valid(p,seed)
    rng=random.Random(t);out=[];end=time.monotonic()+a.total
    for rnd in range(2):
        q=seed if rnd==0 else normalize(n,*seed,rng)
        indices=list(range(len(q[0])));rng.shuffle(indices)
        for drop in indices:
            if time.monotonic()>=end:break
            radius=4+rnd*2
            r=solve(p,q,drop,radius,min(a.seconds,max(.05,end-time.monotonic())))
            out.append(dict(round=rnd,drop=drop,radius=radius,**r))
            Path("matrix-repair-results.json").write_text(json.dumps(out,indent=2)+"\n")
            print(rnd,drop,radius,r["status"],round(r.get("seconds",0),2),flush=True)
            if r["solution"] is not None:return
    print("FINAL",len(out),flush=True)
if __name__=="__main__":main()
