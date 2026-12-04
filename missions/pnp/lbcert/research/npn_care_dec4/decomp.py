"""General Boolean disjoint-support / shared-control decomposition, research only.
All emitted circuits require independent full-table replay."""
import itertools,json,random,time,sys
from pathlib import Path
from functools import lru_cache
from collections import defaultdict
import npn
from missions.pnp.lbcert.generators.hcsreuse import gen
ROOT=Path('/var/lib/lubko/wd/viche')
ZERO=(0,);ONE=(1,)
def X(i):return (2,i)
def NOT(e):
    if e==ZERO:return ONE
    if e==ONE:return ZERO
    if e[0]==3:return e[1]
    return (3,e)
def AND(a,b):
    if a==ZERO or b==ZERO or a==NOT(b):return ZERO
    if a==ONE:return b
    if b==ONE or a==b:return a
    if a[0]==4 and b in a[1:]:return a
    if b[0]==4 and a in b[1:]:return b
    return (4,*sorted((a,b)))
def OR(a,b):return NOT(AND(NOT(a),NOT(b)))
def XOR(a,b):return OR(AND(a,NOT(b)),AND(NOT(a),b))
def mux(x,a,b):return OR(AND(NOT(x),a),AND(x,b))
@lru_cache(maxsize=100000)
def sub(e,vars):
    if e[0]<2:return e
    if e[0]==2:return vars[e[1]]
    if e[0]==3:return NOT(sub(e[1],vars))
    return AND(sub(e[1],vars),sub(e[2],vars))
@lru_cache(maxsize=100000)
def dag(e):
    if e[0]<2:return frozenset([e])
    if e[0]==2:return frozenset()
    if e[0]==3:return dag(e[1])|{e}
    return dag(e[1])|dag(e[2])|{e}
def rank(e):
    a=dag(e); return len(a),sum(x[0]==4 or x[0]<2 for x in a),e
@lru_cache(maxsize=100000)
def eval_expr(n,e):
    if e[0]==0:return 0
    if e[0]==1:return (1<<(1<<n))-1
    if e[0]==2:return gen.input_masks(n)[e[1]]
    if e[0]==3:return ((1<<(1<<n))-1)^eval_expr(n,e[1])
    return eval_expr(n,e[1])&eval_expr(n,e[2])
def compile_expr(n,e):
    gates=[];w={X(i):i for i in range(n)}
    def go(x):
        if x in w:return w[x]
        if x[0]<2:op='and' if x[0] else 'or';a=[]
        elif x[0]==3:op='not';a=[go(x[1])]
        else:op='and';a=[go(x[1]),go(x[2])]
        w[x]=n+len(gates);gates.append((op,a));return w[x]
    out=go(e);return gates,out
def from_steps(n,t,steps):
    f=(1<<(1<<n))-1;w={}
    for i,a in enumerate(gen.input_masks(n)):
        w[a]=X(i);w[f^a]=NOT(X(i))
    for a,b,o,z in steps:
        x,y=w[a],w[b]
        e=[AND(x,y),OR(x,y),AND(x,NOT(y)),AND(y,NOT(x))][o]
        v=eval_expr(n,e)
        assert v==z or v==f^z
        if v!=z:e=NOT(e)
        w[z]=e;w[f^z]=NOT(e)
    assert t in w and eval_expr(n,w[t])==t
    return w[t]
CORE=defaultdict(list)
for r in json.loads((ROOT/'missions/pnp/lbcert/research/general_exact/binary-live.json').read_text()):
    if r['trial']['status']=='found':
        n,t=r['n'],r['table']
        CORE[n,npn.signature(n,t)].append((t,from_steps(n,t,r['trial']['steps'])))
def choose(xs,k=5):
    xs=set(xs)
    if not xs:return ()
    a=sorted(xs,key=rank)
    b=sorted(xs,key=lambda e:(rank(e)[1],rank(e)[0],e))
    return tuple(dict.fromkeys(a[:max(1,k-1)]+b[:max(1,k//2)]))[:k]
def expand_rows(s,r):
    return sum(((r>>j)&1)<<i for j,i in enumerate(s))
def minor(t,s,r,sa,ra):
    return (t>>(expand_rows(s,sa)|expand_rows(r,ra)))&1
def cof(t,n,i,b):
    return sum(((t>>((x&((1<<i)-1))|((x>>i)<<(i+1))|(b<<i)))&1)<<x for x in range(1<<(n-1)))
def active(t,n):
    return tuple(i for i,m in enumerate(gen.input_masks(n)) if ((t&m)>>(1<<i)) != (t&~m))
def combine(n,e,t,bound):
    if eval_expr(n,e)!=t:raise AssertionError(('expr',n,t,e))
    s=compile_expr(n,e)
    if len(s[0])<=bound and gen.valid((n,t,bound),s):return s
    if rank(e)[1]>bound:return None
    s=npn.transport(n,s,tuple(range(n)),(0,)*n,0,bound)
    assert s is None or gen.valid((n,t,bound),s)
    return s
class Solver:
    def __init__(self,seconds=20,beam=4):
        self.end=time.monotonic()+seconds;self.beam=beam;self.memo={};self.stats=defaultdict(int)
    def expired(self):return time.monotonic()>self.end
    def solve(self,t,n):
        key=t,n
        if key in self.memo:return self.memo[key]
        if self.expired():return ()
        f=(1<<(1<<n))-1
        if t==0:return (ZERO,)
        if t==f:return (ONE,)
        ac=active(t,n)
        if len(ac)<n:
            q=sum(((t>>expand_rows(ac,x))&1)<<x for x in range(1<<len(ac)))
            out=tuple(sub(e,tuple(X(i) for i in ac)) for e in self.solve(q,len(ac)))
            self.memo[key]=out;return out
        xs=[]
        if n<=4:
            for src,e in CORE[n,npn.signature(n,t)]:
                for j,(p,fl,o) in enumerate(npn.maps(n,src,t)):
                    vs=tuple(NOT(X(p[i])) if fl[i] else X(p[i]) for i in range(n))
                    a=sub(e,vs);a=NOT(a) if o else a
                    assert eval_expr(n,a)==t;xs.append(a)
                    if j>=15:break
            # A small core's free binary optimum often yields near-optimal paid result;
            # additionally try Shannon choices to improve phase costs.
            if xs and min(rank(e)[0] for e in xs)<=max(n,rank(xs[0])[1]+1):
                self.memo[key]=choose(xs,self.beam);return self.memo[key]
        for i in range(n):
            if self.expired():break
            a,b=cof(t,n,i,0),cof(t,n,i,1)
            vs=tuple(X(j) for j in range(n) if j!=i);x=X(i)
            for e,g in itertools.product(self.solve(a,n-1),self.solve(b,n-1)):
                e,g=sub(e,vs),sub(g,vs)
                xs.append(mux(x,e,g))
                if a&~b==0:xs.append(OR(e,AND(x,g)))
                if b&~a==0:xs.append(OR(g,AND(NOT(x),e)))
                if a^b==(1<<(1<<(n-1)))-1:xs.append(XOR(x,e))
        if n>=4 and not self.expired():
            # disjoint residual-class compression
            for k in range(2,n):
                if self.expired():break
                for S in itertools.combinations(range(n),k):
                    R=tuple(i for i in range(n) if i not in S)
                    res=[sum(minor(t,S,R,a,b)<<b for b in range(1<<len(R))) for a in range(1<<k)]
                    vals=list(dict.fromkeys(res));q=(len(vals)-1).bit_length()
                    if not 1<=q<k or q>2:continue
                    self.stats['disjoint']+=1
                    if q==1:codes=[(0,1)]
                    else:
                        # quotient polarity & bit-swap symmetry: fix first class at zero
                        codes=[(0,*p) for p in itertools.permutations((1,2,3),len(vals)-1) if p[0]!=2]
                    vs=tuple(X(i) for i in S)
                    for code in codes:
                        if self.expired():break
                        assign=dict(zip(vals,code))
                        hs=[sum(((assign[v]>>j)&1)<<a for a,v in enumerate(res)) for j in range(q)]
                        choices=[self.solve(h,k)[:2] for h in hs]
                        if not all(choices):continue
                        absent=[x for x in range(1<<q) if x not in code]
                        fills=[()] if not absent else list(itertools.product([0,(1<<(1<<len(R)))-1,*vals],repeat=len(absent)))
                        for fill in fills:
                            rev=dict(zip(code,vals));rev.update(zip(absent,fill))
                            g=sum(((rev[u]>>b)&1)<<(u|(b<<q)) for b in range(1<<len(R)) for u in range(1<<q))
                            for ge in self.solve(g,q+len(R))[:3]:
                                for es in itertools.product(*choices):
                                    xs.append(sub(ge,tuple(sub(e,vs) for e in es)+tuple(X(i) for i in R)))
                        xs=list(choose(xs,max(self.beam,8)))
        out=choose(xs,self.beam)
        if not self.expired() and n>=4 and not out:raise AssertionError((n,t))
        for e in out:assert eval_expr(n,e)==t
        self.memo[key]=out
        return out
def test():
    rng=random.Random(883)
    for n in range(1,5):
        for t in [0,(1<<(1<<n))-1]+[rng.randrange(1<<(1<<n)) for _ in range(35)]:
            es=Solver(2).solve(t,n)
            assert es,(n,t)
            for e in es:
                s=compile_expr(n,e)
                assert gen.valid((n,t,len(s[0])),s)
    for n in (4,5,6):
        for j in range(10):
            gs=[]
            for i in range(8):
                op=rng.choice(['and','or','not']);aa=[rng.randrange(n+i) for _ in range(1 if op=='not' else 2)];gs.append((op,aa))
            orig=(gs,n+7);t=gen.evaluate(n,orig)
            es=Solver(2).solve(t,n)
            assert es,(n,t)
            for e in es:assert gen.valid((n,t,len(compile_expr(n,e)[0])),compile_expr(n,e))
    print('TEST: randomized scalar/table controls passed',flush=True)
def main():
    if '--test' in sys.argv:test();return
    root=Path('/var/lib/lubko/wd/viche-state/pnp')
    frontier=json.loads((root/'frontier.json').read_text())['gaps']
    cat=json.loads((root/'lbcert/gaps-cache.json').read_text())['gaps']
    targets=[]
    for g in cat:
        p=gen.parse(g.get('statement',''))
        if p and p[0]==6 and g['id'] in frontier and not frontier[g['id']].get('held') and g.get('offerable_now') and not g.get('pr_open'):
            targets.append((g['id'],p,g['statement'],frontier[g['id']]['points']))
    rows=[]
    for gid,(n,t,k),stmt,points in targets:
        st=time.monotonic();solver=Solver(15,6);es=solver.solve(t,n);best=None;direct=None
        for e in es:
            b=rank(e)[0];direct=b if direct is None else min(b,direct)
            s=combine(n,e,t,min(k,len(best[0])-1) if best else k)
            if s:best=s
        row=dict(id=gid,table=t,bound=k,points=points,statement=stmt,direct=direct,solution=best,secs=time.monotonic()-st,stats=dict(solver.stats))
        rows.append(row)
        Path('decomp-results.json').write_text(json.dumps(rows,indent=2)+'\n')
        print(gid,k,direct,len(best[0]) if best else None,round(row['secs'],2),row['stats'],flush=True)
    print('DONE',len(rows),sum(x['solution'] is not None for x in rows),flush=True)
if __name__=='__main__':main()
