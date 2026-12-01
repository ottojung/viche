"""Joint two-output Boolean-relation resynthesis; local research only."""
import argparse,json,random,time,itertools
from pathlib import Path
from pysat.formula import IDPool
from pysat.card import CardEnc,EncType
from pysat.solvers import Cadical195
import signed_care as sc

def local(pool,allowed,full,k,seconds,rng,conflicts=10000,max_rows=128,allow_not=True):
    """Return expressions (op,a,b) with a,b pool indices or local gates."""
    if not 0<=k<=8 or not pool or not full:return None,{"status":"unsupported"}
    assert len(allowed)==4 and (allowed[0]|allowed[1]|allowed[2]|allowed[3])==full
    m=len(pool);end=time.monotonic()+seconds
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
    outputs=[[v.id() for _ in range(m+k)] for _ in range(2)]
    for o in outputs:one(o)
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
            y1,y2=v.id(),v.id()
            for choices,y in zip(outputs,(y1,y2)):
                for i,choice in enumerate(choices):
                    if i<m:s.add_clause([-choice,y if pool[i]>>r&1 else -y])
                    else:
                        z=values[i-m]
                        s.add_clause([-choice,-y,z]);s.add_clause([-choice,y,-z])
            for i,mask in enumerate(allowed):
                if not(mask>>r&1):
                    s.add_clause([-y1 if i&2 else y1,-y2 if i&1 else y2])
        # Sample each distinct local relation signature (not just output labels).
        groups={}
        for r in sc.bits(full):
            pattern=sum((mask>>r&1)<<i for i,mask in enumerate(allowed))
            if pattern!=15:groups.setdefault(pattern,[]).append(r)
        for rows in groups.values():
            for r in rng.sample(rows,min(3,len(rows))):addrow(r)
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
            oi=[next(i for i,x in enumerate(q) if x in model) for q in outputs]
            x,y=(vals[i] for i in oi)
            err=0
            for i,mask in enumerate(allowed):
                region=(x if i&2 else full^x)&(y if i&1 else full^y)
                err|=region&~mask
            if not err:return (g,oi),dict(status='found',rows=len(seen),iterations=iterations)
            bad=list(sc.bits(err))
            assert not any(r in seen for r in bad)
            if len(seen)>=max_rows:return None,dict(status='row_limit',rows=len(seen),iterations=iterations)
            for r in rng.sample(bad,min(12,len(bad),max_rows-len(seen))):addrow(r)
    return None,dict(status='timeout',rows=len(seen),iterations=iterations)

def fixed(n,gates,out,cuts):
    seen=0;todo=[out]
    while todo:
        i=todo.pop()
        if i<n or i in cuts or seen>>(i-n)&1:continue
        seen|=1<<(i-n);op,a,b=gates[i-n]
        todo.append(a)
        if op!=2:todo.append(b)
    return seen

def allowed(inp,g,o,full,cuts,target):
    n=len(inp);ans=[]
    for j in range(4):
        forces={cuts[0]:full if j&2 else 0,cuts[1]:full if j&1 else 0}
        v=list(inp)
        for i,(op,a,b) in enumerate(g,n):
            v.append(forces[i] if i in forces else sc.action(op,v[a],v[b],full))
        ans.append(full^(v[o]^target))
    return ans

def rebuild(inp,gates,out,full,exprs):
    n=len(inp);g=[];v=list(inp);known={t:i for i,t in enumerate(v)};memo={i:i for i in range(n)}
    def add(op,a,b):
        if op!=2:a,b=sorted((a,b))
        else:b=a
        z=sc.action(op,v[a],v[b],full)
        if z in known:return known[z]
        i=n+len(g);g.append((op,a,b));v.append(z);known[z]=i;return i
    def ex(x):
        if type(x)==int:return visit(x)
        op,a,b=x
        return add(op,ex(a),ex(b) if op!=2 else ex(a))
    def visit(i):
        if i not in memo:
            if i in exprs:memo[i]=ex(exprs[i])
            else:
                op,a,b=gates[i-n];memo[i]=add(op,visit(a),visit(b) if op!=2 else visit(a))
        return memo[i]
    o=visit(out)
    return sc.rebuild(inp,g,o,full)

def attempt(inp,g,o,full,cuts,seconds,rng,cap=6,allow_not=True):
    n=len(inp);f=fixed(n,g,o,cuts);removed=len(g)-f.bit_count()
    if removed<2:return None,dict(status='small')
    v=sc.evaluate(inp,g,full);c=sc.cones(n,g);mask=sum(1<<(i-n) for i in cuts)
    if c[cuts[0]]>>(cuts[1]-n)&1 or c[cuts[1]]>>(cuts[0]-n)&1:return None,dict(status='dependent')
    relation=allowed(inp,g,o,full,cuts,v[o])
    care=full
    for r in relation:care&=r
    care=full^care
    if not care:return None,dict(status='no-care')
    choices={v[i]&care:i for i in reversed(range(len(v))) if not(c[i]&mask) and (i<n or f>>(i-n)&1)}
    pool=list(choices);indices=list(choices.values())
    # Use a bounded full divisor set, not a heuristic prefilter of its values.
    k=min(removed-1,cap)
    sol,info=local(pool,[r&care for r in relation],care,k,seconds,rng,allow_not=allow_not)
    info.update(removed=removed,divisors=len(pool),k=k,care=care.bit_count())
    if sol is None:return None,info
    gates,outputs=sol
    expr=list(indices)
    for op,a,b in gates:expr.append((op,expr[a],expr[b]))
    ng,no=rebuild(inp,g,o,full,{cut:expr[q] for cut,q in zip(cuts,outputs)})
    if sc.evaluate(inp,ng,full)[no]!=v[o]:raise AssertionError('joint replay failed')
    if len(ng)>=len(g):return None,dict(info,status='not-improved')
    return (ng,no),info

def run(inp,seed,full,seconds,rng,out,cap=6,allow_not=True):
    g,o=sc.rebuild(inp,*seed,full);n=len(inp);target=sc.evaluate(inp,g,full)[o];end=time.monotonic()+seconds
    attempts=[];rounds=0
    def save():
        out.write_text(json.dumps(dict(cost=len(g),gates=g,output=o,attempts=attempts),indent=2)+'\n')
    save()
    while time.monotonic()<end:
        rounds+=1;cones=sc.cones(n,g)
        singles={i:len(g)-sc.fixed(n,g,o,i).bit_count() for i in range(n,n+len(g))}
        pairs=[]
        for a,b in itertools.combinations(singles,2):
            if cones[b]>>(a-n)&1:continue
            # Only pairs with overlapping cones or a common consumer are useful.
            shared=bool(cones[a]&cones[b])
            consumer=any({i,j}=={a,b} for _,i,j in g)
            if not(shared or consumer):continue
            removed=len(g)-fixed(n,g,o,(a,b)).bit_count()
            if not 3<=removed<=cap+3:continue
            synergy=removed-singles[a]-singles[b]
            pairs.append((-synergy,abs(removed-4),rng.random(),a,b))
        pairs.sort();changed=False
        for _,_,_,a,b in pairs:
            left=end-time.monotonic()
            if left<=0:break
            st=time.monotonic()
            sol,info=attempt(inp,g,o,full,(a,b),min(left,4),rng,cap,allow_not)
            attempts.append(dict(cuts=[a,b],round=rounds,seconds=time.monotonic()-st,**info))
            if sol:
                g,o=sol;assert sc.evaluate(inp,g,full)[o]==target
                print('best',len(g),'attempts',len(attempts),'info',info,flush=True);save();changed=True;break
            if len(attempts)%20==0:print('progress',len(attempts),len(g),info,flush=True);save()
        if not changed:break
    save();print('final',len(g),'attempts',len(attempts),'rounds',rounds,flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mirror');p.add_argument('revision');p.add_argument('gid',type=int);p.add_argument('output',type=Path)
    p.add_argument('--seconds',type=float,default=120);p.add_argument('--seed',type=int,default=41);p.add_argument('--cap',type=int,default=6)
    a=p.parse_args();blob,rows,g,o=sc.load(a.mirror,a.revision,a.gid);n=len(rows)
    print('source',a.revision,blob,'gates',len(g),flush=True)
    run(sc.matrix_inputs(n),(g,o),(1<<(n*n))-1,a.seconds,random.Random(a.seed),a.output,a.cap)
    d=json.loads(a.output.read_text());d.update(rows=rows,revision=a.revision,blob=blob,source=a.gid);a.output.write_text(json.dumps(d,indent=2)+'\n')
if __name__=='__main__':main()
