"""Offline disjoint-support decomposition and paid phase assignment.
Every produced ordinary AND/OR/NOT circuit is replayed on its full table.
No compilation, claim, receipt, or publication."""
import itertools,json,collections,time,functools,random,subprocess
from general_core import full,masks,active,compress,atomic
from live_search import run
from general_bounds import Bounds,decreases
from targeted import norm
from general_core import orbit

def cofactor_groups(t,n,S):
    T=tuple(i for i in range(n) if i not in S)
    def expand(r,vs):return sum((r>>i&1)<<v for i,v in enumerate(vs))
    groups={}
    for a in range(1<<len(S)):
        aa=expand(a,S)
        q=sum((t>>(aa|expand(b,T))&1)<<b for b in range(1<<len(T)))
        groups.setdefault(q,[]).append(a)
        if len(groups)>2:return None
    if len(groups)!=2:return None
    (a,ga),(b,gb)=groups.items()
    g=sum(1<<i for i in gb)
    h=sum(((b if x&1 else a)>>(x>>1)&1)<<x for x in range(1<<(len(T)+1)))
    return g,h,T

def decomposition(t,n):
    for k in range(2,n):
        for S in itertools.combinations(range(n),k):
            z=cofactor_groups(t,n,S)
            if z is not None:yield S,*z

def control():
    rng=random.Random(47)
    for n in range(3,7):
        for _ in range(100):
            S=tuple(sorted(rng.sample(range(n),rng.randrange(2,n))))
            T=tuple(i for i in range(n) if i not in S)
            g=rng.randrange(1<<(1<<len(S)));h=rng.randrange(1<<(1<<(len(T)+1)))
            if g in (0,full(len(S))):continue
            table=sum((h>>((g>>sum((r>>i&1)<<j for j,i in enumerate(S))&1)|sum((r>>i&1)<<(j+1) for j,i in enumerate(T)))&1)<<r for r in range(1<<n))
            for S,g,h,T in decomposition(table,n):
                actual=sum((h>>((g>>sum((r>>i&1)<<j for j,i in enumerate(S))&1)|sum((r>>i&1)<<(j+1) for j,i in enumerate(T)))&1)<<r for r in range(1<<n))
                assert actual==table
    print('decomposition controls passed',flush=True)

# AIG representation: a signal is (wire index, complement bit). AIG gates
# are AND of two signed signals; share equal semantics only within a DAG.
class DAG:
    def __init__(self,n):
        self.n=n;self.wires=list(masks(n));self.gates=[]
        self.index={w:(i,0) for i,w in enumerate(self.wires)}
        self.index.update({w^full(n):(i,1) for i,w in enumerate(self.wires)})
    def val(self,z):return self.wires[z[0]]^(full(self.n) if z[1] else 0)
    def and_(self,a,b):
        z=self.val(a)&self.val(b)
        if z in self.index:return self.index[z]
        if z in (0,full(self.n)):raise ValueError('constant intermediate')
        j=len(self.wires);self.wires.append(z);self.gates.append((a,b))
        self.index[z]=(j,0);self.index[z^full(self.n)]=(j,1)
        return j,0
    def lift(self,n,table,steps,inputs):
        f=full(n);canon=lambda z:min(z&f,(z&f)^f)
        wire={}
        for i,v in enumerate(masks(n)):
            z=canon(v);a=inputs[i];wire[z]=(a[0],a[1]^int(z!=v))
        for x,y,op,z in steps:
            a,b=wire[x],wire[y]
            flip=lambda q:(q[0],q[1]^1)
            if op==0:c=self.and_(a,b);val=x&y
            elif op==1:c=flip(self.and_(flip(a),flip(b)));val=x|y
            elif op==2:c=self.and_(a,flip(b));val=x&~y
            else:c=self.and_(b,flip(a));val=y&~x
            assert canon(val)==z
            wire[z]=(c[0],c[1]^int((val&f)!=z))
        z=canon(table);a=wire[z]
        return a[0],a[1]^int(table!=z)
    def phase(self,out):
        # Every binary node has exactly two choices: produce AND of its
        # signed operands or OR of their complements. A signal needing
        # both polarities pays for one shared inverter. Inputs start positive.
        # Keep only the transitive cone, allowing semantic sharing.
        needed=set();todo=[out[0]]
        while todo:
            i=todo.pop()
            if i<self.n or i in needed:continue
            needed.add(i);todo.extend(x[0] for x in self.gates[i-self.n])
        order=sorted(needed);m=len(order)
        if m>18:raise ValueError('phase enumeration too large')
        inv_index={i:j for j,i in enumerate(order)}
        best=None;best_phase=None
        for bits in range(1<<m):
            demand={};phase={i:(bits>>j)&1 for i,j in inv_index.items()}
            for i in order:
                for a,b in self.gates[i-self.n]:
                    demand[a]=demand.get(a,0)|(1<<(b^phase[i]))
            demand[out[0]]=demand.get(out[0],0)|(1<<out[1])
            cost=sum(bool(d& (1<<(1-phase.get(i,0)))) for i,d in demand.items())
            if best is None or cost<best:best=cost;best_phase=phase
            if best==0:break
        phase=best_phase;mapping={(i,0):i for i in range(self.n)};g=[]
        def get(i,s):
            if (i,s) not in mapping:
                g.append(('not',[mapping[i,1-s]]));mapping[i,s]=self.n+len(g)-1
            return mapping[i,s]
        for i in order:
            p=phase[i];a,b=self.gates[i-self.n]
            aa=get(a[0],a[1]^p);bb=get(b[0],b[1]^p)
            g.append(('or' if p else 'and',[aa,bb]));mapping[i,p]=self.n+len(g)-1
        o=get(*out)
        assert len(g)==m+best
        return g,o,best

def replay(n,t,g,o):
    ws=list(masks(n));f=full(n)
    for op,a in g:
        assert all(0<=x<len(ws) for x in a)
        if op=='not':assert len(a)==1;z=ws[a[0]]^f
        elif op=='and':z=ws[a[0]]&ws[a[1]]
        elif op=='or':z=ws[a[0]]|ws[a[1]]
        else:raise ValueError(op)
        ws.append(z)
    assert ws[o]==t
    return True

class Engine:
    def __init__(self):
        self.B=Bounds(json.load(open('binary-live.json')))
        for r in json.load(open('targeted.json')):
            if r['status']=='none':
                for z in orbit(r['table'],r['n']):
                    n,z=norm(z,r['n']);self.B.extra[n,z]=max(self.B.extra.get((n,z),0),r['bound_tested']+1)
        self.core={}
        # Pre-existing witness database indexed by the full NPN orbit.
        # Reconstruct the transform by direct small-variable permutation.
        for r in json.load(open('binary-live.json')):
            if r['trial']['status']=='found':
                self.core[r['n'],r['table']]=r
    @functools.lru_cache(None)
    def solve_free(self,t,n,k,seconds=3):
        if n<=4:
            key=self.B.index[n][t];r=self.core.get((n,key))
            if r and r['upper']<=k:
                # Small direct search is cheap; a known orbit bound avoids
                # spending time on a provably impossible smaller budget.
                k=r['upper']
        a=run(t,n,k,seconds=seconds,cap=2000000)
        return a.get('steps') if a['status']=='found' else None
    def candidate(self,t,n,k):
        best=None;stats=collections.Counter()
        for S,g,h,T in decomposition(t,n):
            stats['decompositions']+=1
            q=len(S);r=len(T)+1
            B1=self.B.solve(g,q,1)[0];B2=self.B.solve(h,r,1)[0]
            if B1+B2>k:continue
            for budget in range(B1+B2,min(k,B1+B2+2)+1):
                for a in range(B1,budget-B2+1):
                    wg=self.solve_free(g,q,a)
                    wh=self.solve_free(h,r,budget-a)
                    if wg is None or wh is None:continue
                    D=DAG(n)
                    try:
                        G=D.lift(q,g,wg,[(i,0) for i in S])
                        H=D.lift(r,h,wh,[G]+[(i,0) for i in T])
                        assert D.val(H)==t
                        gs,o,c=D.phase(H);replay(n,t,gs,o)
                    except ValueError:continue
                    stats['replays']+=1
                    if best is None or len(gs)<len(best[0]):best=(gs,o,c,list(S),budget)
                    if len(gs)<=k:return best,stats
        return best,stats

def main():
    control();E=Engine();d=json.load(open('sketch-snapshot.json'));rows=[]
    for q in d['rows']:
        r=q['packet']
        if not r.get('offerable_now') or r.get('held_now') or r.get('pr_open')!=0:continue
        t=int(r['title'].split('table ')[1].split()[0]);u=r['value_max']
        if len(active(t,6))!=6:continue
        lb=E.B.solve(t,6,1)[0]+decreases(t,6)[1]
        st=time.monotonic();w,stats=E.candidate(t,6,u)
        row=dict(id=r['id'],table=t,upper=u,lower=lb,stats=stats,seconds=time.monotonic()-st)
        if w:
            g,o,c,S,b=w;row.update(witness=(g,o),size=len(g),nots=c,subset=S,binary_budget=b)
        rows.append(row)
        if stats or w:print(row,flush=True)
        atomic('decomp-results.json',rows)
    print('SUMMARY',len(rows),'decomp',sum(r['stats'].get('decompositions',0)>0 for r in rows),'witness',sum('witness'in r for r in rows),'closed',sum(r.get('size')==r['lower'] for r in rows),flush=True)
if __name__=='__main__':main()
