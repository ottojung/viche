"""One-NOT constructive search on partial one-hot matrices.
Research only: every circuit is independently replayed; no proof receipt.
"""
import functools,itertools,json,random,time,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[5]))
from missions.pnp.lbcert.generators.promise import gen as p

N=6;M=6;FULL=(1<<36)-1
SUBS=[tuple(i for i in range(6) if s>>i&1) for s in range(64)]
POP=[s.bit_count() for s in range(64)]

def tr(t):
    return sum((t>>(6*i+j)&1)<<(6*j+i) for i in range(6) for j in range(6))

def partition(low,high):
    """Minimum unshared grouped-row DNF cost, before union DAG factoring."""
    req=[(low>>(6*i))&63 for i in range(6)]
    allow=[(high>>(6*i))&63 for i in range(6)]
    l=[0]*64;u=[63]*64;cost=[999]*64;pat=[0]*64
    for s in range(1,64):
        bit=s&-s;i=bit.bit_length()-1;t=s^bit
        l[s]=l[t]|req[i];u[s]=u[t]&allow[i]
        if l[s]&~u[s]:continue
        c=l[s]
        if not c:
            cost[s]=0;pat[s]=0
        elif u[s]==63:
            # Choosing every column simplifies to the row group alone.
            cost[s]=POP[s] if s!=63 else 1;pat[s]=63
        else:
            cost[s]=POP[c] if s==63 else POP[c]+POP[s];pat[s]=c
    dp=[999]*64;choice=[0]*64;dp[0]=0
    for s in range(1,64):
        bit=s&-s
        t=s
        while t:
            if t&bit:
                v=cost[t]+dp[s^t]
                if v<dp[s]:dp[s]=v;choice[s]=t
            t=(t-1)&s
    assert choice[63]
    groups=[];s=63
    while s:
        t=choice[s];assert t
        if pat[t]:groups.append((t,pat[t]))
        s^=t
    return max(0,dp[63]-1),groups

def build(groups,dual=False,transpose=False):
    if not groups:return ('and',) if dual else ('or',)
    sets=[];shapes=[]
    for rs,cs in groups:
        if dual:
            # Complement of a positive rectangle on the one-hot domain.
            ids={i for i in SUBS[63^rs]}|{6+j for j in SUBS[63^cs]}
            if not ids:return ('or',)
            shapes.append((len(sets),None));sets.append(ids)
        elif rs==63 and cs==63:
            return ('and',)
        elif rs==63:
            shapes.append((len(sets),None));sets.append({6+j for j in SUBS[cs]})
        elif cs==63:
            shapes.append((len(sets),None));sets.append(set(SUBS[rs]))
        else:
            shapes.append((len(sets),len(sets)+1));sets.extend([set(SUBS[rs]),{6+j for j in SUBS[cs]}])
    unions=p.shared_unions(sets)
    terms=[unions[i] if j is None else p.combine('and',unions[i],unions[j]) for i,j in shapes]
    e=p.join('and' if dual else 'or',terms)
    return p.remap(e,6,6) if transpose else e

def expr_bits(e,values):
    if isinstance(e,int):return values[e]
    if e[0]=='not':return FULL^expr_bits(e[1],values)
    q=FULL if e[0]=='and' else 0
    for x in e[1:]:
        z=expr_bits(x,values)
        q=q&z if e[0]=='and' else q|z
    return q

VALUES=p.input_tables(12,p.domain(('matrix',6,6,99,0,'FanInTwo'))[1])
@functools.lru_cache(maxsize=16384)
def care(lo,hi):
    assert lo&~hi==0
    if not lo:return ('or',)
    if hi==FULL:return ('and',)
    es=[]
    for dual in (False,True):
        a,b=(FULL^hi,FULL^lo) if dual else (lo,hi)
        for transpose in (False,True):
            q,r=(tr(a),tr(b)) if transpose else (a,b)
            _,groups=partition(q,r)
            e=build(groups,dual,transpose)
            bits=expr_bits(e,VALUES)
            assert not lo&~bits and not bits&~hi,(lo,hi,bits,groups,dual,transpose)
            es.append(e)
    return min(es,key=lambda e:len(p.compile_expr(12,e)[0]))

def simpl(op,a,b):
    if a==b:return a
    if a==('and',):return b if op=='and' else a
    if a==('or',):return b if op=='or' else a
    if b==('and',):return a if op=='and' else b
    if b==('or',):return a if op=='or' else b
    return p.combine(op,a,b)

@functools.lru_cache(maxsize=4)
def library(depth):
    _,rows,_=p.domain(('matrix',6,6,99,0,'FanInTwo'))
    es,cost,levels=p.formula_library(12,tuple(rows),False,depth)
    return [(b,es[b],cost[b]) for b in es if b not in (0,FULL)]

def baseline(t):
    problem=('matrix',6,6,99,t,'FanInTwo')
    a=p.heuristic(problem,seconds=.05)
    b=care(t,t)
    sol=p.compact(problem,*p.compile_expr(12,b))
    candidates=[w for w in [a,sol] if w and p.valid(problem,w) and sum(op=='not' for op,_ in w[0])<=1]
    return min(candidates,key=lambda w:len(w[0])) if candidates else None

def solve(t,seconds=1.0,depth=1,target=None):
    problem=('matrix',6,6,99,t,'FanInTwo')
    a=baseline(t);best=a
    start=time.monotonic();attempts=0
    # Prioritize low-cost masks which agree with target or its complement.
    ls=sorted(library(depth),key=lambda r:(r[2]-.08*max((r[0]&t).bit_count(),(r[0]&~t&FULL).bit_count()),r[0]))
    for mask,b,cost in ls:
        nb=('not',b)
        # f = A or (not B and C).
        a=care(t&mask,t)
        c=care(t&~mask,t|mask)
        e=simpl('or',a,simpl('and',nb,c))
        # f = A and (not B or C).
        d=care(t,t|mask)
        f=care(t&mask,t|(FULL^mask))
        g=simpl('and',d,simpl('or',nb,f))
        for x in (e,g):
            if expr_bits(x,VALUES)!=t:raise AssertionError((t,mask,x))
            w=p.compact(problem,*p.compile_expr(12,x))
            if w and p.valid(problem,w) and sum(op=='not' for op,_ in w[0])<=1:
                if best is None or len(w[0])<len(best[0]):best=w
        attempts+=1
        if target is not None and best and len(best[0])<=target:break
        if time.monotonic()-start>seconds:break
    return best,attempts,time.monotonic()-start

def main():
    rng=random.Random(1346)
    for i in range(250):
        hi=rng.randrange(1<<36);lo=hi&rng.randrange(1<<36);e=care(lo,hi);b=expr_bits(e,VALUES)
        assert not lo&~b and not b&~hi
    print('250 random care controls passed',flush=True)
    rs=json.load(open('transfer-results.json'));rs=[r for r in rs if r['kind']=='one']
    rs.sort(key=lambda r:(r['offer'] is not True,-r['lower'],r['table']))
    # Focus target first even when held.
    rs.sort(key=lambda r:r['table']!=6852223361)
    out=[];start=time.monotonic()
    for r in rs:
        t=r['table'];base=baseline(t);w,attempts,secs=solve(t,seconds=.7,depth=1,target=r['lower'])
        n=len(w[0]) if w else None;old=len(base[0]) if base else None
        assert n is None or n>=r['lower'],(r,n)
        x=dict(id=r['id'],table=t,lower=r['lower'],baseline=old,upper=n,attempts=attempts,seconds=secs,witness=w,offer=r['offer'])
        out.append(x)
        if len(out)%10==0 or n==r['lower'] or t==6852223361:
            print('progress',len(out),r['id'],r['lower'],old,n,'improved',sum(q['upper'] is not None and (q['baseline'] is None or q['upper']<q['baseline']) for q in out),'exact',sum(q['upper']==q['lower'] for q in out),'elapsed',round(time.monotonic()-start),flush=True)
        Path('care-results.json').write_text(json.dumps(out,indent=2)+'\n')
    print('DONE',len(out),flush=True)
if __name__=='__main__':main()
