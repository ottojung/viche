"""Experimental SAT witness search with live-gate connectivity constraints."""
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[5]))
from missions.pnp.lbcert.generators.promise import gen as g

def solve(p):
    from pysat.solvers import Cadical195
    from pysat.card import CardEnc,EncType
    n,rows,target=g.domain(p);k=p[3];allow=p[-1]=="FanInTwo"
    if not 1<=k<=24 or n>16 or len(rows)>64:raise ValueError("unsupported size")
    clauses=[];nv=0
    def new():
        nonlocal nv
        nv+=1;return nv
    def one(xs):
        nonlocal nv
        enc=CardEnc.equals(lits=xs,bound=1,top_id=nv,encoding=EncType.seqcounter)
        nv=max(nv,enc.nv);clauses.extend(enc.clauses)
    options=[];readers=[[] for _ in range(n+k)]
    for i in range(k):
        opts=[]
        for a in range(n+i):
            for b in range(a,n+i):
                for op in ("and","or"):
                    v=new();opts.append((v,op,[a,b]))
                    readers[a].append(v)
                    if b!=a:readers[b].append(v)
            if allow:
                v=new();opts.append((v,"not",[a]));readers[a].append(v)
        options.append(opts);one([o[0] for o in opts])
    # A smaller witness can be padded by live identity gates, so restricting
    # all k gates to the output cone is harmless for positive searches.
    for i in range(n,n+k-1):clauses.append(readers[i])
    # Direct selector implies the correct value on each promise row.
    for r,row in enumerate(rows):
        ws=[bool(row>>i&1) for i in range(n)]+[new() for _ in range(k)]
        def lit(x,truth):return x if truth else -x
        def c(*lits):
            if any(x is True for x in lits):return
            clauses.append([x for x in lits if x is not False])
        def val(i,t):
            x=ws[i]
            return x==t if type(x) is bool else lit(x,t)
        for i,opts in enumerate(options):
            q=ws[n+i]
            for v,op,args in opts:
                a=args[0]
                if op=="not":
                    c(-v,-q,val(a,False));c(-v,q,val(a,True))
                else:
                    b=args[1]
                    if op=="and":
                        c(-v,-q,val(a,True));c(-v,-q,val(b,True))
                        c(-v,q,val(a,False),val(b,False))
                    else:
                        c(-v,q,val(a,False));c(-v,q,val(b,False))
                        c(-v,-q,val(a,True),val(b,True))
        clauses.append([ws[-1] if target>>r&1 else -ws[-1]])
    print("vars",nv,"clauses",len(clauses),flush=True)
    # Cadical195 supports conflict budgets, not asynchronous interrupt in
    # all PySAT builds; outer invocation supplies a hard process deadline.
    with Cadical195(bootstrap_with=clauses) as s:
        s.conf_budget(1200000)
        result=s.solve_limited()
        print("solver result",result,flush=True)
        if result is not True:return None
        model=set(s.get_model())
    gates=[(op,args) for opts in options for v,op,args in opts if v in model]
    sol=(gates,n+k-1)
    if not g.valid(p,sol):raise ValueError("independent replay rejected SAT model")
    return g.compact(p,*sol) or sol

if __name__=="__main__":
    p=("matrix",5,5,8,11768929,"FanInTwo")
    t=time.monotonic();sol=solve(p)
    print("result",sol,"seconds",round(time.monotonic()-t,2),flush=True)
    if sol is not None:Path("/tmp/viche-70172-live-sat.json").write_text(json.dumps(sol))
