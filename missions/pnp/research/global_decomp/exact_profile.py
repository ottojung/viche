"""Finite circuit synthesis by depth profile; no formal proof claims.
The full-care general lane and monotone extremal lane are separate.
Only replay-verified witnesses are reported as improvements.
"""
import itertools,json,random,time,threading,argparse
from pathlib import Path
from pysat.formula import IDPool
from pysat.card import CardEnc,EncType
from pysat.solvers import Solver

def extremal(n,t):
    return [x for x in range(1<<n) if
            (t>>x&1 and all(not(t>>(x^(1<<i))&1) for i in range(n) if x>>i&1)) or
            (not(t>>x&1) and all(t>>(x|1<<i)&1 for i in range(n) if not x>>i&1))]

def verify(n,t,g,o):
    for x in range(1<<n):
        v=[(x>>i)&1 for i in range(n)]
        for op,a,b in g:
            assert op in (0,1,2) and 0<=a<len(v) and 0<=b<len(v)
            v.append(v[a]&v[b] if op==0 else v[a]|v[b] if op==1 else 1^v[a])
        if v[o]!=(t>>x&1):return False
    return True

def solve(n,t,profile,seconds,mono,seed):
    k=sum(profile);depth=[0]*n+[d for d,w in enumerate(profile,1) for _ in range(w)]
    pool=IDPool();clauses=[];sels=[];ops=[]
    def one(xs):
        if not xs:clauses.append([])
        else:clauses.extend(CardEnc.equals(xs,1,vpool=pool,encoding=EncType.seqcounter).clauses)
    for j in range(k):
        q=n+j;d=depth[q]
        choices=[(a,b) for a,b in itertools.combinations(range(q),2)
                 if max(depth[a],depth[b])==d-1]
        if not mono:choices +=[(a,a) for a in range(q) if depth[a]==d-1]
        sel={ab:pool.id() for ab in sorted(choices)}
        op=pool.id()
        one(list(sel.values()));sels.append(sel);ops.append(op)
        for (a,b),z in sel.items():
            if a==b:clauses.append([-z,-op])
    # Lexicographic pair ordering at a given depth, strict for identical
    # gate operation. Same-wire pair means unary NOT in general mode.
    for j in range(k-1):
        if depth[n+j]!=depth[n+j+1]:continue
        for ab,z in sels[j].items():
            for cd,w in sels[j+1].items():
                if ab>cd:clauses.append([-z,-w])
                elif ab==cd:
                    if ab[0]==ab[1]:clauses.append([-z,-w])
                    else:clauses.extend([[-z,-w,-ops[j]],[-z,-w,ops[j+1]]])
    # Require all internal nodes and all essential inputs to be used.
    # This is a constructive search restriction (not a proof of optimum).
    for j in range(k-1):
        clauses.append([z for i in range(j+1,k) for ab,z in sels[i].items() if n+j in ab])
    for i in range(n):
        if any((t>>x^t>>(x^(1<<i)))&1 for x in range(1<<n)):
            clauses.append([z for s in sels for ab,z in s.items() if i in ab])
    # Incremental CEGIS: general circuits must replay all assignments.
    rng=random.Random(seed);rows=extremal(n,t)
    if not mono:
        rng.shuffle(rows);rows=rows[:12]
    seen=set();end=time.monotonic()+seconds;iterations=0
    with Solver(name='glucose4',bootstrap_with=clauses) as s:
        def addrow(x):
            if x in seen:return
            seen.add(x);vs=[pool.id() for _ in range(k)]
            for j,sel in enumerate(sels):
                A,B=pool.id(),pool.id();y=vs[j];o=ops[j]
                # Pair selection; one-hot pair choices include NOT(a).
                unary=[]
                for (a,b),z in sel.items():
                    for i,u in ((a,A),(b,B)):
                        if i<n:s.add_clause([-z,u if x>>i&1 else -u])
                        else:
                            v=vs[i-n];s.add_clause([-z,-v,u]);s.add_clause([-z,v,-u])
                    if a==b:unary.append(z)
                nn=pool.id()
                for z in unary:s.add_clause([-z,nn])
                s.add_clause([-nn,*unary])
                s.add_clause([-nn,-A,-y]);s.add_clause([-nn,A,y])
                for c in ((-o,-A,y),(-o,-B,y),(-o,A,B,-y),(o,A,-y),(o,B,-y),(o,-A,-B,y)):
                    s.add_clause([nn,*c])
            s.add_clause([vs[-1] if t>>x&1 else -vs[-1]])
        for x in rows:addrow(x)
        while time.monotonic()<end:
            iterations+=1
            timer=threading.Timer(max(.001,end-time.monotonic()),s.interrupt);timer.start()
            try:answer=s.solve_limited(expect_interrupt=True)
            finally:timer.cancel();s.clear_interrupt()
            if answer is not True:return None,dict(status='unsat' if answer is False else 'unknown',rows=len(seen),iterations=iterations)
            val={x for x in s.get_model() if x>0};g=[]
            for j,sel in enumerate(sels):
                a,b=next(ab for ab,z in sel.items() if z in val)
                g.append((2 if a==b else int(ops[j] in val),a,b))
            wrong=[]
            for x in range(1<<n):
                v=[(x>>i)&1 for i in range(n)]
                for op,a,b in g:v.append(v[a]&v[b] if op==0 else v[a]|v[b] if op==1 else 1^v[a])
                if v[-1]!=(t>>x&1):wrong.append(x)
            if not wrong:return (g,n+k-1),dict(status='found',rows=len(seen),iterations=iterations)
            assert not mono and not set(wrong)&seen
            for x in rng.sample(wrong,min(8,len(wrong))):addrow(x)
    return None,dict(status='unknown',rows=len(seen),iterations=iterations)

def comps(k):
    if k==0:yield ();return
    for a in range(1,k+1):
        for p in comps(k-a):yield (a,*p)

def profiles(k,baseline):
    p=[x+(1,) for x in comps(k-1) if len(x)>=2 and len(x)<=9 and max(x)<=7 and all(x[i]<=2*sum(x[i+1:])+2 for i in range(len(x)))]
    def rank(x):
        a=list(x)+[0]*12;b=list(baseline)+[0]*12
        return sum(abs(u-v) for u,v in zip(a,b))+abs(len(x)-len(baseline))
    p.sort(key=rank);return p

def main():
    p=argparse.ArgumentParser();p.add_argument('table',type=int);p.add_argument('k',type=int);p.add_argument('output',type=Path);p.add_argument('--seconds',type=float,default=300);p.add_argument('--per-profile',type=float,default=5);p.add_argument('--mono',action='store_true');p.add_argument('--seed',type=int,default=17);p.add_argument('--n',type=int,default=6)
    a=p.parse_args();end=time.monotonic()+a.seconds;result=[]
    base=(4,3,3,2,1,1)
    for profile in profiles(a.k,base):
        if time.monotonic()>=end:break
        st=time.monotonic()
        sol,info=solve(a.n,a.table,profile,min(a.per_profile,end-st),a.mono,a.seed+len(result))
        if sol:assert verify(a.n,a.table,*sol)
        result.append(dict(profile=profile,seconds=time.monotonic()-st,witness=sol,**info))
        a.output.write_text(json.dumps(dict(n=a.n,table=a.table,k=a.k,mono=a.mono,results=result),indent=2)+'\n')
        print(profile,info,flush=True)
        if sol:break
if __name__=='__main__':main()
