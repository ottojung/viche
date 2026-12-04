"""SAT repair of a near-witness, with exact semantic audit. No Lean/desk operations."""
import json,random,time,threading,sys
from pathlib import Path
from pysat.formula import IDPool
from pysat.card import CardEnc,EncType
from pysat.solvers import Solver
from missions.pnp.lbcert.generators.hcsreuse import gen

def solve(n,target,k,near,seconds=9):
    start=time.monotonic()
    pool=IDPool()
    rows=set()
    clauses=[]
    v=pool.id
    ops=("and","or","not")
    sel=[]
    diffs=[]
    phases=[]
    def onehot(xs):
        clauses.append(xs)
        for i,a in enumerate(xs):
            for b in xs[i+1:]:clauses.append([-a,-b])
    for i,(op,inputs) in enumerate(near[0]):
        w=n+i
        a=[v(("a",i,j)) for j in range(w)]
        b=[v(("b",i,j)) for j in range(w)]
        o=[v(("o",i,j)) for j in ops]
        onehot(a);onehot(b);onehot(o)
        # Canonicalize commutative operands, and fix the unused NOT operand.
        for x in range(w):
            for y in range(x):
                clauses.append([o[2],-a[x],-b[y]])
            if x:
                clauses.append([-o[2],-b[x]])
        ai,bi=(inputs[0],0) if op=="not" else sorted(inputs)
        same=[a[ai],b[bi],o[ops.index(op)]]
        phases.extend(same)
        d=v(("d",i));diffs.append(d)
        # A differing gate is exactly a change of type or operands.
        for lit in same:clauses.append([d,lit])
        clauses.append([-d]+[-lit for lit in same])
        sel.append((a,b,o))
    bounds={}
    for r in (2,3,4,5,6):
        if r>=k:continue
        act=v(("radius",r));bounds[r]=act
        cnf=CardEnc.atmost(diffs,bound=r,vpool=pool,encoding=EncType.seqcounter)
        clauses.extend([[-act]+c for c in cnf.clauses])
    def addrow(s,row):
        if row in rows:return
        rows.add(row)
        vals=[v(("wire",row,j)) for j in range(n+k)]
        for j in range(n):s.add_clause([vals[j] if row>>j&1 else -vals[j]])
        for i,(a,b,o) in enumerate(sel):
            u,z=v(("aval",row,i)),v(("bval",row,i))
            y=vals[n+i]
            for choices,p in ((a,u),(b,z)):
                for x,lit in enumerate(choices):
                    s.add_clause([-lit,-p,vals[x]])
                    s.add_clause([-lit,p,-vals[x]])
            s.append_formula([
                [-o[0],-u,-z,y],[-o[0],u,-y],[-o[0],z,-y],
                [-o[1],u,z,-y],[-o[1],-u,y],[-o[1],-z,y],
                [-o[2],u,y],[-o[2],-u,-y]])
        s.add_clause([vals[near[1]] if target>>row&1 else -vals[near[1]]])
    orig=gen.evaluate(n,near)
    assert orig is not None and len(near[0])==k
    wrong=[j for j in range(1<<n) if (orig^target)>>j&1]
    rng=random.Random(target)
    sample=list(range(1<<n));rng.shuffle(sample)
    stats=[]
    with Solver(name="glucose42",bootstrap_with=clauses) as s:
        s.set_phases(phases)
        for row in wrong+sample[:16]:addrow(s,row)
        for r in bounds:
            remaining=seconds-(time.monotonic()-start)
            if remaining<=0:break
            # Bound each exact radius independently. Add CEGIS rows on mismatch.
            end=time.monotonic()+min(remaining,1.8 if r<4 else 3)
            models=0
            while time.monotonic()<end:
                t=threading.Timer(max(.001,end-time.monotonic()),s.interrupt);t.start()
                try:ok=s.solve_limited(assumptions=[bounds[r]],expect_interrupt=True)
                finally:t.cancel();t.join();s.clear_interrupt()
                if ok is not True:
                    stats.append((r,"UNSAT" if ok is False else "budget",len(rows),models))
                    break
                model=set(x for x in s.get_model() if x>0)
                circuit=[]
                for a,b,o in sel:
                    op=ops[next(j for j,x in enumerate(o) if x in model)]
                    aa=next(j for j,x in enumerate(a) if x in model)
                    bb=next(j for j,x in enumerate(b) if x in model)
                    circuit.append((op,[aa] if op=="not" else [aa,bb]))
                sol=(circuit,near[1])
                actual=gen.evaluate(n,sol)
                assert actual is not None
                assert all((actual^target)>>j&1==0 for j in rows)
                if gen.valid((n,target,k),sol):
                    return sol,stats+[(r,"SAT",len(rows),models+1)]
                wrong=[j for j in sample if (actual^target)>>j&1]
                for j in wrong[:8]:addrow(s,j)
                models+=1
    return None,stats
def test():
    rng=random.Random(1001)
    for j in range(20):
        n=4;k=7
        gates=[(rng.choice(("and","or")),sorted(rng.sample(range(n+i),2))) for i in range(k)]
        sol=(gates,n+k-1);target=gen.evaluate(n,sol)
        near=([*gates],sol[1])
        op,inputs=near[0][-1];near[0][-1]=("and" if op=="or" else "or",inputs)
        got,stats=solve(n,target,k,near,seconds=2)
        assert got and gen.valid((n,target,k),got),(j,stats)
    print("20/20 known one-edit repairs exact",flush=True)
def main():
    if "--control" in sys.argv:test();return
    data=json.loads(Path("care2-results.json").read_text())
    out=[]
    for r in data:
        if not r.get("best"):continue
        st=time.monotonic();sol,stats=solve(6,r["table"],r["bound"],r["best"])
        o={**r,"solution":sol,"sat_stats":stats,"sat_secs":time.monotonic()-st}
        out.append(o)
        Path("sat-repair-results.json").write_text(json.dumps(out,indent=2)+"\n")
        print(r["id"],"FOUND" if sol else "-",stats,"seconds",round(o["sat_secs"],2),flush=True)
    print("DONE",sum(r["solution"] is not None for r in out),"/",len(out),flush=True)
if __name__=="__main__":main()
