"""Eight virtual inputs for two four-crowns, or sixteen for four crowns.

On each original promised pair, merging opposite banks in adjacent blocks
gives a pair (or singleton) of virtual signals. The target is an edge of
a disjoint union of bipartite crown graphs. Search the quotient semantics,
then lift the witness and replay every original promised input.
"""
import itertools,json,random,time,threading,argparse
from pathlib import Path
from pysat.formula import IDPool
from pysat.card import CardEnc,EncType
from pysat.solvers import Solver
import signed_care as sc

def mapping(blocks):
    n=4*blocks
    # Adjacent block pair orientation: left even/right odd is X, right
    # even/left odd is Y. This is the known checked 21-gate construction's
    # eight-signal quotient for two crowns.
    return [(i//8)*8+((i%8)%4)+(4 if (i//4)%2 != bank else 0)
            for bank in (0,1) for i in range(n)]

def domain(blocks):
    n=4*blocks;m=mapping(blocks);seen={}
    for i in range(n):
        for j in range(n):
            x=(1<<m[i])|(1<<m[n+j]);b=i//4==j//4 and i%4!=j%4
            if x in seen:assert seen[x]==b
            seen[x]=b
    return n,m,sorted(seen.items())

def quotient_witness(blocks,g,o):
    n,m,rows=domain(blocks);inv=[[i for i,x in enumerate(m) if x==j] for j in range(n)]
    assert all(len(x)==2 for x in inv)
    out=[(1,*x) for x in inv]
    out.extend((op,2*n+a,2*n+b) for op,a,b in g)
    # Virtual input j is physical wire 2n+j. Gate j follows n virtual
    # inputs, so every virtual index maps to original index +2n.
    outid=2*n+o
    target=sum((i//4==j//4 and i%4!=j%4)<<(i*n+j) for i in range(n) for j in range(n))
    assert sc.evaluate(sc.matrix_inputs(n),out,(1<<(n*n))-1)[outid]==target
    return out,outid

def solve(n,rows,k,seconds,seed,profile=None):
    rng=random.Random(seed);pool=IDPool();cs=[];sels=[];ops=[]
    dep=[0]*n+[d for d,w in enumerate(profile,1) for _ in range(w)] if profile else None
    def one(xs):
        if not xs:cs.append([])
        else:cs.extend(CardEnc.equals(xs,1,vpool=pool,encoding=EncType.seqcounter).clauses)
    for j in range(k):
        q=n+j
        pairs=[(a,b) for a,b in itertools.combinations(range(q),2)
               if dep is None or max(dep[a],dep[b])==dep[q]-1]
        sel={ab:pool.id() for ab in pairs};one(list(sel.values()));sels.append(sel);ops.append(pool.id())
    if dep:
        for j in range(k-1):
            if dep[n+j]!=dep[n+j+1]:continue
            for ab,z in sels[j].items():
                for cd,w in sels[j+1].items():
                    if ab>cd:cs.append([-z,-w])
                    elif ab==cd:cs.extend([[-z,-w,-ops[j]],[-z,-w,ops[j+1]]])
    for j in range(k-1):cs.append([z for i in range(j+1,k) for ab,z in sels[i].items() if n+j in ab])
    for i in range(n):cs.append([z for s in sels for ab,z in s.items() if i in ab])
    # Every one-hot/two-hot sample is relevant. CEGIS starts with a
    # stratified subset, then checks the exact complete quotient.
    start=time.monotonic();end=start+seconds;seen=set();iterations=0
    with Solver(name='glucose4',bootstrap_with=cs) as s:
        def addrow(x,b):
            if x in seen:return
            seen.add(x);vs=[pool.id() for _ in range(k)]
            for j,sel in enumerate(sels):
                A,B=pool.id(),pool.id();y=vs[j];o=ops[j]
                for (a,c),z in sel.items():
                    for i,u in ((a,A),(c,B)):
                        if i<n:s.add_clause([-z,u if x>>i&1 else -u])
                        else:
                            v=vs[i-n];s.add_clause([-z,-v,u]);s.add_clause([-z,v,-u])
                for cl in ((-o,-A,y),(-o,-B,y),(-o,A,B,-y),(o,A,-y),(o,B,-y),(o,-A,-B,y)):s.add_clause(cl)
            s.add_clause([vs[-1] if b else -vs[-1]])
        for bit in (False,True):
            a=[(x,b) for x,b in rows if b==bit]
            for x,b in rng.sample(a,min(8,len(a))):addrow(x,b)
        while time.monotonic()<end:
            iterations+=1;timer=threading.Timer(max(.001,end-time.monotonic()),s.interrupt);timer.start()
            try:ans=s.solve_limited(expect_interrupt=True)
            finally:timer.cancel();s.clear_interrupt()
            if ans is not True:return None,dict(status='unsat' if ans is False else 'unknown',rows=len(seen),iterations=iterations)
            val={x for x in s.get_model() if x>0};g=[(int(ops[j] in val),*next(ab for ab,z in sel.items() if z in val)) for j,sel in enumerate(sels)]
            bad=[]
            for x,b in rows:
                v=[(x>>i)&1 for i in range(n)]
                for op,a,c in g:v.append(v[a]|v[c] if op else v[a]&v[c])
                if v[-1]!=b:bad.append((x,b))
            if not bad:return (g,n+k-1),dict(status='found',rows=len(seen),iterations=iterations)
            assert not any(x in seen for x,b in bad)
            for x,b in rng.sample(bad,min(10,len(bad))):addrow(x,b)
    return None,dict(status='unknown',rows=len(seen),iterations=iterations)

def main():
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--blocks',type=int,choices=(2,4),default=2);p.add_argument('--seconds',type=float,default=300);p.add_argument('--seed',type=int,default=71);a=p.parse_args()
    n,m,rows=domain(a.blocks);k=12 if a.blocks==2 else 26
    print('quotient',n,'rows',len(rows),'positive',sum(b for x,b in rows),'gate budget',k,flush=True)
    # Check constructive known 13-gate virtual witness (for two crowns).
    if a.blocks==2:
        # X_i AND OR(Y_j: j != i), sharing two pair unions.
        g=[(1,4,5),(1,6,7),(1,5,9),(1,4,9),(1,8,7),(1,8,6),(0,0,10),(0,1,11),(0,2,12),(0,3,13),(1,14,15),(1,16,17),(1,18,19)]
        lifted=quotient_witness(2,g,20);assert len(lifted[0])==21
    end=time.monotonic()+a.seconds;results=[]
    # The first run is unrestricted topology for this exact quotient.
    profiles=[None]
    if a.blocks==2:
        from exact_profile import profiles as pf
        profiles+=pf(k,(4,4,2,1,1))
    for prof in profiles:
        left=end-time.monotonic()
        if left<=0:break
        st=time.monotonic();sol,info=solve(n,rows,k,min(left,90 if prof is None else 8),a.seed+len(results),prof)
        result=dict(profile=prof,seconds=time.monotonic()-st,**info)
        if sol:
            result['quotient']=sol;result['lifted']=quotient_witness(a.blocks,*sol)
        results.append(result);a.output.write_text(json.dumps(dict(blocks=a.blocks,k=k,rows=rows,results=results),indent=2)+'\n')
        print(result['profile'],info,flush=True)
        if sol:break
    print('final',len(results),sum(x['status']=='found' for x in results),flush=True)
if __name__=='__main__':main()
