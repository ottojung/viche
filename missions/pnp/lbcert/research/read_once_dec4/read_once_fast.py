"""Exact bounded read-once synthesis on a finite promise.

A live state with n signals and n-1 binary gates remaining admits a
read-once tree if every signal is live and must be consumed. Unary NOT
gates count against a separate budget. This is an exact tree solver, not
a claim about arbitrary circuits or arbitrary live sets.
"""
import argparse,collections,functools,itertools,json,random,time
from pathlib import Path

class Limit(Exception):pass

def bits(s):
    while s:
        b=s&-s;yield b.bit_length()-1;s^=b

def splits(s):
    # Exactly one orientation, smaller cardinality on left; equal halves
    # use the lower mask. Deterministic ordering.
    a=(s-1)&s
    out=[]
    while a:
        b=s^a
        if a.bit_count()<b.bit_count() or (a.bit_count()==b.bit_count() and a<b):
            out.append((a,b))
        a=(a-1)&s
    return sorted(out,key=lambda x:(x[0].bit_count(),x[0]))

class Exact:
    def __init__(self,signals,rows,maxnot,cap=200000,seconds=.3):
        self.x=tuple(signals);self.full=(1<<rows)-1
        self.maxnot=maxnot;self.cap=cap;self.until=time.monotonic()+seconds
        self.work=0;self.cache={};self.sol={};self.sig={};self.group={};self.pairs={}
        self.masks=[sum((v>>r&1)<<i for i,v in enumerate(signals)) for r in range(rows)]
        assert maxnot>=0 and all(0<=v<=self.full for v in signals)
    def tick(self,n=1):
        self.work+=n
        if self.work>self.cap or (self.work&255)==0 and time.monotonic()>self.until:raise Limit
    def forms(self,S):
        if S in self.cache:return self.cache[S]
        self.tick()
        if S.bit_count()==1:
            i=S.bit_length()-1;d={self.x[i]:(0,i)}
        else:
            d={}
            def add(v,c,e):
                if c<=self.maxnot and (v not in d or c<d[v][0]):d[v]=(c,e)
            for a,b in splits(S):
                for x,(cx,ex) in self.forms(a).items():
                    for y,(cy,ey) in self.forms(b).items():
                        self.tick();c=cx+cy
                        if c<=self.maxnot:
                            add(x&y,c,('a',ex,ey));add(x|y,c,('o',ex,ey))
        if self.maxnot:
            # The outermost NOT can be removed, yielding a smaller formula.
            # One application suffices: consecutive NOTs are unnecessary.
            for v,(c,e) in list(d.items()):
                self.tick()
                if c<self.maxnot and (v^self.full not in d or c+1<d[v^self.full][0]):
                    d[v^self.full]=(c+1,('n',e))
        self.cache[S]=d
        return d
    def classmask(self,S,r,signed,direction):
        # Signed: equal projected signatures. Monotone: upper closure of
        # positive r, or lower closure of negative r, on selected inputs.
        sig=self.masks[r]&S
        key=S,sig,signed,direction
        if key in self.group:return self.group[key]
        z=self.full
        for i in bits(sig):
            self.tick();z&=self.x[i]
        if signed or direction==1:
            if not signed:z=self.full
            for i in bits(S^sig):
                self.tick();z&=~self.x[i]
        self.group[key]=z
        return z
    def accept(self,S,P,Q,u):
        key=S,P,Q,bool(u),0
        if key in self.pairs:return self.pairs[key]
        z=0
        for p in bits(P):
            self.tick()
            if not (self.classmask(S,p,bool(u),0)&Q):z|=1<<p
        self.pairs[key]=z;return z
    def reject(self,S,P,Q,u):
        key=S,P,Q,bool(u),1
        if key in self.pairs:return self.pairs[key]
        z=0
        for q in bits(Q):
            self.tick()
            if not (self.classmask(S,q,bool(u),1)&P):z|=1<<q
        self.pairs[key]=z;return z
    def feasible(self,S,P,Q,u):
        return self.accept(S,P,Q,u)==P
    def solve(self,S,P,Q,u):
        key=S,P,Q,u
        if key in self.sol:return self.sol[key]
        self.tick()
        if not self.feasible(S,P,Q,u):self.sol[key]=None;return None
        if S.bit_count()<=2:
            for v,(c,e) in self.forms(S).items():
                if c<=u and not(P&~v or Q&v):
                    self.sol[key]=e;return e
            self.sol[key]=None;return None
        if u:
            e=self.solve(S,Q,P,u-1)
            if e is not None:self.sol[key]=('n',e);return self.sol[key]
        # A partition with a child that cannot classify one of its forced
        # rows is rejected before enumeration. Left child enumerated exactly
        # with minimum unary cost per semantic value.
        for a,b in splits(S):
            self.tick()
            # Compute each side's possible coverage. These are necessary
            # conditions only; actual children must be exact read-once.
            al=self.accept(a,P,Q,u);bl=self.accept(b,P,Q,u)
            ar=self.reject(a,P,Q,u);br=self.reject(b,P,Q,u)
            use_or=(al|bl)==P;use_and=(ar|br)==Q
            if not use_or and not use_and:continue
            mustp=P&~bl;mustq=Q&~br
            for v,(c,e) in self.forms(a).items():
                self.tick()
                if c>u:continue
                if use_or and not(v&Q or mustp&~v):
                    f=self.solve(b,P&~v,Q,u-c)
                    if f is not None:self.sol[key]=('o',e,f);return self.sol[key]
                if use_and and not(P&~v or mustq&v):
                    f=self.solve(b,P,Q&v,u-c)
                    if f is not None:self.sol[key]=('a',e,f);return self.sol[key]
        self.sol[key]=None;return None

def replay(e,x,full):
    if isinstance(e,int):return x[e],1<<e,0
    a,S,c=replay(e[1],x,full)
    if e[0]=='n':return a^full,S,c+1
    b,T,d=replay(e[2],x,full);assert not(S&T)
    return (a&b if e[0]=='a' else a|b),S|T,c+d

def query(signals,rows,P,Q,u,cap=200000,seconds=.3):
    assert signals and not(P&Q)
    st=time.monotonic();q=Exact(signals,rows,u,cap,seconds);S=(1<<len(signals))-1
    try:e=q.solve(S,P,Q,u);status='found' if e is not None else 'none'
    except Limit:e=None;status='limit'
    if e is not None:
        v,s,k=replay(e,signals,q.full);assert s==S and k<=u and not(P&~v or Q&v)
    return dict(status=status,witness=e,work=q.work,seconds=round(time.monotonic()-st,6))

def exhaustive(x,rows,u):
    # Independent enumeration of all ordered binary tree shapes, all
    # operand permutations, binary operators, and up to u unary nodes.
    full=(1<<rows)-1
    @functools.lru_cache(None)
    def rec(order,budget):
        if len(order)==1:out={x[order[0]]}
        else:
            out=set()
            for split in range(1,len(order)):
                for left in range(budget+1):
                    for a in rec(order[:split],left):
                        for b in rec(order[split:],budget-left):
                            out.update((a&b,a|b))
        if budget:out.update(v^full for v in rec(order,budget-1))
        return out
    return set().union(*(rec(order,u) for order in itertools.permutations(range(len(x)))))

def controls():
    rng=random.Random(20261204);tests=0
    for n in range(1,5):
        for _ in range(15):
            rows=rng.randrange(3,9);full=(1<<rows)-1
            x=[rng.randrange(full+1) for i in range(n)]
            for u in range(3):
                values=exhaustive(x,rows,u)
                # Validate the complete form DP and care-aware solver separately.
                q=Exact(x,rows,u,cap=2000000,seconds=2)
                assert set(q.forms((1<<n)-1))==values
                for i in range(10):
                    P=rng.randrange(full+1);Q=rng.randrange(full+1)&~P
                    expected=any(not(P&~v or Q&v) for v in values)
                    r=query(x,rows,P,Q,u,cap=2000000,seconds=2)
                    assert r['status']!='limit' and (r['status']=='found')==expected,(x,u,P,Q,r,values)
                    tests+=1
    print('Independent exact controls',tests,flush=True)

def samples(path,cap,secs):
    rows=[];seen=set()
    for line in Path(path).read_text().splitlines():
        if not line.startswith('RO '):continue
        n,u,t,*a=map(int,line.split()[1:]);assert n==len(a)
        key=(u,t,tuple(a))
        if key not in seen:seen.add(key);rows.append(key)
    counts=collections.Counter();out=[]
    for u,t,a in rows:
        r=query(a,36,t,((1<<36)-1)^t,u,cap,secs)
        counts[len(a),u,r['status']]+=1
        out.append(dict(n=len(a),not_budget=u,target=t,signals=a,**r))
        if len(out)%20==0:print('progress',len(out),dict(counts),flush=True)
    Path('read-once-fast-results.json').write_text(json.dumps(out,indent=2)+'\n')
    print('FINAL',len(out),dict(counts),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--test',action='store_true');p.add_argument('--samples');p.add_argument('--cap',type=int,default=200000);p.add_argument('--seconds',type=float,default=.3);a=p.parse_args()
    if a.test:controls()
    if a.samples:samples(a.samples,a.cap,a.seconds)
