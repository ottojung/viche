"""Exact local synthesis with CEGIS on a finite one-hot care set.

Every new gate reads only an input or earlier gate. All divisor gates are
already reachable outside the removed cone; no hidden retained-cone cost.
UNSAT applies only to the selected window and divisors, not the full circuit.
"""
import argparse,hashlib,json,random,time
from pathlib import Path
from pysat.formula import IDPool
from pysat.card import CardEnc,EncType
from pysat.solvers import Cadical195
import signed_care as sc

def local(pool,want,care,k,seconds,rng,conflicts=12000,max_rows=256,allow_not=True):
    """Return expressions (op,a,b) with a,b pool indices or local gates."""
    if not 1<=k<=8 or not pool or not care:return None,{'status':'unsupported'}
    pool=[x&care for x in pool];want&=care
    m=len(pool);full=care;end=time.monotonic()+seconds
    v=IDPool();sel=[];ops=[];clauses=[]
    def one(xs):clauses.extend(CardEnc.equals(lits=xs,bound=1,vpool=v,encoding=EncType.seqcounter).clauses)
    for j in range(k):
        a=[v.id() for _ in range(m+j)];b=[v.id() for _ in range(m+j)]
        op=[v.id() for _ in range(3 if allow_not else 2)]
        one(a);one(b);one(op);sel.append((a,b));ops.append(op)
        # For commutative operators, require selected A index <= B index.
        # Cumulative prefix avoids quadratic selector-pair constraints.
        pref=[v.id() for _ in a]
        for i,(x,z) in enumerate(zip(b,pref)):
            clauses.append([-x,z])
            if i:
                clauses.extend([[-pref[i-1],z],[-z,pref[i-1],x]])
            else:clauses.append([-z,x])
        for i,x in enumerate(a):
            if i:clauses.extend([-oo,-x,-pref[i-1]] for oo in op[:2])
    seen=set();iterations=0
    with Cadical195(bootstrap_with=clauses) as s:
        def addrow(r):
            if r in seen:return
            seen.add(r);values=[]
            for j in range(k):
                av,bv,y=v.id(),v.id(),v.id();values.append(y)
                for aidx,(choices,operand) in enumerate(zip(sel[j],(av,bv))):
                    for i,choice in enumerate(choices):
                        if i<m:
                            s.add_clause([-choice,operand if pool[i]>>r&1 else -operand])
                        else:
                            z=values[i-m]
                            s.add_clause([-choice,-operand,z]);s.add_clause([-choice,operand,-z])
                an,orr=ops[j][:2]
                s.add_clause([-an,-y,av]);s.add_clause([-an,-y,bv]);s.add_clause([-an,y,-av,-bv])
                s.add_clause([-orr,y,-av]);s.add_clause([-orr,y,-bv]);s.add_clause([-orr,-y,av,bv])
                if allow_not:
                    nn=ops[j][2];s.add_clause([-nn,-y,-av]);s.add_clause([-nn,y,av])
            s.add_clause([values[-1] if want>>r&1 else -values[-1]])
        pos=list(sc.bits(want));neg=list(sc.bits(care^want))
        for r in rng.sample(pos,min(5,len(pos)))+rng.sample(neg,min(5,len(neg))):addrow(r)
        while time.monotonic()<end:
            iterations+=1;s.conf_budget(conflicts)
            result=s.solve_limited()
            if result is not True:
                return None,dict(status='unsat' if result is False else 'unknown',rows=len(seen),iterations=iterations)
            model=set(x for x in s.get_model() if x>0)
            vals=list(pool);g=[]
            for j in range(k):
                a=next(i for i,x in enumerate(sel[j][0]) if x in model)
                b=next(i for i,x in enumerate(sel[j][1]) if x in model)
                op=next(i for i,x in enumerate(ops[j]) if x in model)
                if op==2:b=a
                vals.append(sc.action(op,vals[a],vals[b],full));g.append((op,a,b))
            err=vals[-1]^want
            if not err:return g,dict(status='found',rows=len(seen),iterations=iterations)
            # Add both polarities of counterexample; prefer unseen cases.
            bad1=list(sc.bits(err&want));bad0=list(sc.bits(err&~want))
            if len(seen)>=max_rows:return None,dict(status='row_limit',rows=len(seen),iterations=iterations)
            assert not any(r in seen for r in bad1+bad0)
            for r in rng.sample(bad1,min(6,len(bad1)))+rng.sample(bad0,min(6,len(bad0))):addrow(r)
    return None,dict(status='timeout',rows=len(seen),iterations=iterations)

def attempt(inp,g,o,full,cut,seconds,rng,cap=5,allow_not=True):
    n=len(inp);fixed=sc.fixed(n,g,o,cut);removed=len(g)-fixed.bit_count()
    if removed<2:return None,dict(status='small')
    v=sc.evaluate(inp,g,full)
    care=sc.evaluate(inp,g,full,(cut,0))[o]^sc.evaluate(inp,g,full,(cut,full))[o]
    want=v[cut]&care
    cone=sc.cones(n,g)
    # Only free divisors outside the private cone and not dependent on cut.
    candidates={v[i]&care:i for i in reversed(range(len(v))) if not (cone[i]>>(cut-n)&1)
                and (i<n or (fixed>>(i-n)&1))}
    pool=list(candidates);indices=[candidates[x] for x in pool]
    if want in candidates:
        expr=candidates[want];info=dict(status='alias',rows=0,iterations=0)
    else:
        k=min(removed-1,cap)
        solution,info=local(pool,want,care,k,seconds,rng,allow_not=allow_not)
        if solution is None:return None,dict(info,removed=removed,divisors=len(pool),k=k)
        exprs=list(indices)
        for op,a,b in solution:exprs.append((op,exprs[a],exprs[b]))
        expr=exprs[-1]
    ng,no=sc.rebuild(inp,g,o,full,cut,expr)
    if sc.evaluate(inp,ng,full)[no]!=sc.evaluate(inp,g,full)[o]:raise AssertionError('window replay failed')
    if len(ng)>=len(g):return None,dict(info,status='not-improved',removed=removed,divisors=len(pool))
    return (ng,no),dict(info,removed=removed,divisors=len(pool))

def run(inp,seed,full,seconds,rng,out,cap=5):
    g,o=sc.rebuild(inp,*seed,full);target=sc.evaluate(inp,g,full)[o];n=len(inp);end=time.monotonic()+seconds
    attempts=[];rounds=0
    def save():
        out.write_text(json.dumps(dict(cost=len(g),gates=g,output=o,attempts=attempts),indent=2)+'\n')
    save()
    while time.monotonic()<end:
        rounds+=1
        cuts=[(len(g)-sc.fixed(n,g,o,i).bit_count(),i) for i in range(n,n+len(g))]
        # Prioritize windows with 3-6 removable gates; gigantic windows are
        # less plausible at the cap. Shuffle equal priorities.
        cuts=[(m,i) for m,i in cuts if m>=2]
        cuts.sort(key=lambda x:(abs(x[0]-min(cap+1,4)),rng.random()))
        changed=False
        for m,i in cuts:
            left=end-time.monotonic()
            if left<=0:break
            st=time.monotonic()
            sol,info=attempt(inp,g,o,full,i,min(left,3.0),rng,cap)
            attempts.append(dict(cut=i,round=rounds,seconds=time.monotonic()-st,**info))
            if sol:
                g,o=sol;assert sc.evaluate(inp,g,full)[o]==target
                print('best',len(g),'cut',i,info,'attempts',len(attempts),flush=True);save();changed=True;break
            if len(attempts)%20==0:print('progress',len(attempts),'cost',len(g),info,flush=True);save()
        if not changed:
            # A different sampled counterexample ordering sometimes solves a
            # formerly unknown local SAT problem. Never repeat an unbounded run.
            if rounds>=3:break
    save();print('final',len(g),'attempts',len(attempts),'rounds',rounds,flush=True)
    return g,o

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mirror');p.add_argument('revision');p.add_argument('gid',type=int);p.add_argument('output',type=Path)
    p.add_argument('--seconds',type=float,default=120);p.add_argument('--seed',type=int,default=44);p.add_argument('--cap',type=int,default=5)
    a=p.parse_args();blob,rows,g,o=sc.load(a.mirror,a.revision,a.gid)
    n=len(rows);full=(1<<(n*n))-1
    print('source',a.revision,blob,'gates',len(g),flush=True)
    run(sc.matrix_inputs(n),(g,o),full,a.seconds,random.Random(a.seed),a.output,a.cap)
    d=json.loads(a.output.read_text());d.update(rows=rows,revision=a.revision,blob=blob,source=a.gid);a.output.write_text(json.dumps(d,indent=2)+'\n')
if __name__=='__main__':main()
