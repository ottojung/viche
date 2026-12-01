"""Research: SAT completion of a monotone circuit after a fixed closed prefix."""
import itertools,random,time,threading

def masks(n):
    return [sum(1<<x for x in range(1<<n) if x>>i&1) for i in range(n)]

def replay(n,g,o):
    v=masks(n)
    for op,args in g:
        a,b=args
        if not 0<=a<len(v) or not 0<=b<len(v):raise ValueError('wire')
        if op=='and':v.append(v[a]&v[b])
        elif op=='or':v.append(v[a]|v[b])
        else:raise ValueError('operation')
    return v[o]

def boundary(n,t):
    for x in range(1<<n):
        if t>>x&1:
            if all(not(t>>(x^(1<<i))&1) for i in range(n) if x>>i&1):yield x
        elif all(t>>(x|(1<<i))&1 for i in range(n) if not x>>i&1):yield x

def prefix(n,g,subset):
    order=sorted(subset);m={i:i for i in range(n)};out=[]
    for j in order:
        op,args=g[j]
        if not all(a in m for a in args):raise ValueError('not closed')
        m[n+j]=n+len(out);out.append((op,[m[a] for a in args]))
    return out

def ideals(n,g,p):
    for ids in itertools.combinations(range(len(g)),p):
        if all(all(a<n or a-n in ids for a in g[j][1]) for j in ids):
            yield prefix(n,g,ids)

def solve(n,t,k,pre=(),seconds=2,seed=0,solver='glucose4'):
    """Only a SAT witness is meaningful; UNSAT concerns this prefix and encoding."""
    from pysat.formula import IDPool
    from pysat.card import CardEnc,EncType
    from pysat.solvers import Solver
    if len(pre)>=k:raise ValueError('prefix too long')
    if any((t>>x&1) and not(t>>(x|1<<i)&1) for x in range(1<<n) for i in range(n)):
        raise ValueError('not increasing')
    fixed=masks(n)
    for op,(a,b) in pre:fixed.append(fixed[a]&fixed[b] if op=='and' else fixed[a]|fixed[b])
    rows=list(boundary(n,t));pool=IDPool();clauses=[]
    def V(*q):return pool.id(q)
    def add(*c):clauses.append(list(c))
    def one(xs):
        clauses.extend(CardEnc.equals(lits=xs,bound=1,vpool=pool,encoding=EncType.seqcounter).clauses)
    start=len(fixed);end=n+k
    for w in range(start,end):
        left=[V('l',w,i) for i in range(w)];right=[V('r',w,i) for i in range(w)]
        one(left);one(right)
        for i in range(w):
            for j in range(i+1):add(-left[i],-right[j])
        op=V('or',w)
        for x in rows:
            a,b,z=V('a',w,x),V('b',w,x),V('z',w,x)
            for i in range(w):
                for sel,d in ((left[i],a),(right[i],b)):
                    if i<start:add(-sel,d if fixed[i]>>x&1 else -d)
                    else:
                        v=V('z',i,x);add(-sel,-d,v);add(-sel,d,-v)
            # AND when op=false, OR otherwise.
            add(op,-z,a);add(op,-z,b);add(op,z,-a,-b)
            add(-op,z,-a);add(-op,z,-b);add(-op,-z,a,b)
            if w==end-1:add(z if t>>x&1 else -z)
    # Every earlier gate must be used. A circuit with fewer gates is not
    # excluded as a possible upper bound by reporting UNSAT only as research.
    for w in range(start,end-1):
        add(*[V(side,j,w) for j in range(w+1,end) for side in ('l','r')])
    # Require essential input use, even if it occurred in the fixed prefix.
    used={a for _,args in pre for a in args}
    for i in range(n):
        if i not in used and any((t>>x^t>>(x^(1<<i)))&1 for x in range(1<<n)):
            add(*[V(side,j,i) for j in range(start,end) for side in ('l','r')])
    with Solver(name=solver,bootstrap_with=clauses) as s:
        rng=random.Random(seed)
        s.set_phases([v if rng.randrange(2) else -v for v in range(1,pool.top+1)])
        timer=threading.Timer(max(.001,seconds),s.interrupt)
        timer.daemon=True;timer.start()
        try:r=s.solve_limited(expect_interrupt=True)
        finally:timer.cancel();timer.join()
        if r is not True:return None,dict(status='unsat' if r is False else 'timeout',rows=len(rows),clauses=len(clauses))
        model=set(v for v in s.get_model() if v>0)
        out=list(pre)
        for w in range(start,end):
            a=next(i for i in range(w) if V('l',w,i) in model)
            b=next(i for i in range(w) if V('r',w,i) in model)
            out.append(('or' if V('or',w) in model else 'and',[a,b]))
        if replay(n,out,end-1)!=t:raise ValueError('full replay failed')
        return (out,end-1),dict(status='sat',rows=len(rows),clauses=len(clauses))


def improve(n,t,witness,target,seconds=5,seed=1000):
    """Optional upper-witness search. No claim of minimality on failure."""
    try:
        import pysat.solvers
    except ImportError:
        return None
    if not witness or not 0<seconds<=60 or not 2<=n<=7:
        return None
    g,o=witness;g=list(g);neg=False;full=(1<<(1<<n))-1
    if len(g)>16 or len(g)!=target+1 or o!=n+len(g)-1:return None
    if g[-1][0]=='not':
        neg=True;t^=full;o=g[-1][1][0];g=g[:-1];target-=1
    if any(op not in ('and','or') or len(a)!=2 for op,a in g):return None
    if replay(n,g,o)!=t:return None
    if any(t>>x&1 and not(t>>(x|1<<i)&1) for x in range(1<<n) for i in range(n)):return None
    end=time.monotonic()+seconds;rng=random.Random(seed);seen=set();tries=0
    groups=[]
    for p in range(max(0,target-8),min(target,10)):
        arr=list(ideals(n,g,p));rng.shuffle(arr)
        if arr:groups.append(arr)
    while groups and time.monotonic()<end:
        for arr in list(groups):
            if not arr:groups.remove(arr);continue
            pre=arr.pop();key=repr(pre)
            if key in seen:continue
            seen.add(key);tries+=1
            left=end-time.monotonic()
            if left<=.02:return None
            w,_=solve(n,t,target,pre,min(1.5,left),seed=seed+tries)
            if w:
                g2,o2=w
                if neg:g2.append(('not',[o2]));o2=n+len(g2)-1
                return g2,o2
            if time.monotonic()>=end:return None
    return None
