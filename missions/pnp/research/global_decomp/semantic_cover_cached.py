"""Global DAG selection from a bounded semantic library, with alternative producers.

A selected noninput truth mask costs one gate, no matter how many parents
use it. Every producer reads strictly lower-ranked masks, guaranteeing an
acyclic circuit. Select a cover of the target (OR) or of its complement
(AND) using a single global cardinality bound. This is a restricted
constructive search: UNSAT is not a circuit lower bound.
"""
import argparse,collections,functools,itertools,json,random,time,threading
from pathlib import Path
from pysat.formula import IDPool
from pysat.card import CardEnc,EncType
from pysat.solvers import Solver
from missions.pnp.lbcert.generators.promise import gen as pg
import signed_care as sc

@functools.lru_cache(maxsize=6)
def library(n,mono,depth):
    p=('matrix',n,n,100,0,'Monotone2' if mono else 'FanInTwo')
    ni,rows,_=pg.domain(p)
    table,cost,levels=pg.formula_library(ni,tuple(rows),not mono,depth)
    inp=sc.matrix_inputs(n)
    assert set(inp)<=set(cost)
    return cost,tuple(tuple(x) for x in levels),tuple(inp)

def producers(v,cost,levels,full,mono,slack,cap,rng):
    k=cost[v];out=set()
    if k==0:return []
    if not mono and cost.get(full^v,k)>=0 and cost.get(full^v,k)<k:out.add((2,full^v,full^v))
    # Both operands lower formula rank, with near-minimal formula sum.
    # OR/AND operands must be sub/supermasks respectively. Check exact union
    # via the smaller of subset enumeration and a direct partner scan.
    for op,aim,flip in ((1,v,0),(0,full^v,full)):
        for i in range(k):
            for j in range(i,min(k,k+slack-i)):
                aa=[x^flip for x in levels[i] if (x^flip)&~aim==0]
                bb=[x^flip for x in levels[j] if (x^flip)&~aim==0]
                if not aa or not bb:continue
                bset=set(bb)
                for a in aa:
                    need=aim&~a
                    if 1<<a.bit_count()<len(bb):
                        sub=a
                        while True:
                            b=need|sub
                            if b in bset and a!=b:out.add((op,*sorted((a^flip,b^flip))))
                            if not sub:break
                            sub=(sub-1)&a
                    else:
                        for b in bb:
                            if a|b==aim and a!=b:out.add((op,*sorted((a^flip,b^flip))))
    # All minimal producers plus a bounded random sample of near-minimal.
    # A cap is explicit, so absence of a solution remains restricted.
    a=sorted(out,key=lambda e:(cost[e[1]]+(cost[e[2]] if e[0]!=2 else 0),e))
    if len(a)>cap:
        keep=a[:cap//2];tail=a[cap//2:]
        a=keep+rng.sample(tail,min(len(tail),cap-len(keep)))
    return a

@functools.lru_cache(maxsize=4)
def producer_index(n,mono,depth,slack,cap):
    """Enumerate each pair of low-rank semantic masks once per library."""
    cost,levels,inp=library(n,mono,depth);full=(1<<(n*n))-1
    graph=collections.defaultdict(set)
    for i in range(depth):
        for j in range(i,min(depth,depth+slack-i)):
            for a in levels[i]:
                for b in levels[j]:
                    if i==j and a>=b:continue
                    for op,v in ((0,a&b),(1,a|b)):
                        k=cost.get(v,-1)
                        if max(i,j)<k and i+j+1<=k+slack:
                            graph[v].add((op,*sorted((a,b))))
    if not mono:
        for v,k in cost.items():
            if cost.get(full^v,k)<k:graph[v].add((2,full^v,full^v))
    result={}
    for v,edges in graph.items():
        opts=sorted(edges,key=lambda e:(cost[e[1]]+(cost[e[2]] if e[0]!=2 else 0),e))
        if len(opts)>cap:
            rng=random.Random(v)
            opts=opts[:cap//2]+rng.sample(opts[cap//2:],cap-cap//2)
        result[v]=tuple(opts)
    return result


def solve(n,t,k,mono,depth,seconds,seed,mode,slack=1,cap=48):
    start=time.monotonic();rng=random.Random(seed+t)
    cost,levels,inputs=library(n,mono,depth);full=(1<<(n*n))-1
    index=producer_index(n,mono,depth,slack,cap)
    if not 0<t<full:return None,dict(status='unsupported')
    # Mode OR covers true cells; AND covers false cells via supersets.
    op=1 if mode=='or' else 0;flip=0 if op else full;aim=t^flip
    terms=[v for v in cost if v^flip and (v^flip)&~aim==0 and cost[v]<k]
    # Reverse-expand all alternatives of all cover terms, then solve their
    # shared dependencies. Cap producer fanout, not number of terms.
    graph={};todo=list(terms)
    while todo:
        v=todo.pop()
        if v in graph or cost[v]==0:continue
        ps=index.get(v,())
        graph[v]=ps
        for _,a,b in ps:
            if cost[a]:todo.append(a)
            if cost[b]:todo.append(b)
        if time.monotonic()-start>seconds:return None,dict(status='build-timeout',nodes=len(graph),terms=len(terms))
    pool=IDPool();nv={v:pool.id() for v in sorted(graph)}
    tv={v:pool.id() for v in terms}
    clauses=[];pv={};choices={}
    for v,ps in graph.items():
        zz=[]
        for op0,a,b in ps:
            z=pool.id();zz.append(z);pv[z]=(op0,a,b)
            clauses.append([-z,nv[v]])
            for q in {a,b}:
                if q in nv:clauses.append([-z,nv[q]])
        clauses.append([-nv[v],*zz])
        # One producer is sufficient; no need to force extra irrelevant gates.
        if len(zz)>1:clauses.extend(CardEnc.atmost(zz,1,vpool=pool,encoding=EncType.seqcounter).clauses)
        choices[v]=zz
    for v,z in tv.items():
        if v in nv:clauses.append([-z,nv[v]])
    for i in sc.bits(aim):
        options=[tv[v] for v in terms if ((v^flip)>>i&1)]
        if not options:return None,dict(status='uncovered',nodes=len(graph),terms=len(terms))
        clauses.append(options)
    # If r terms are used, their OR/AND tree costs r-1, thus +1.
    pay=list(nv.values())+list(tv.values())
    if len(pay)>k+1:clauses.extend(CardEnc.atmost(pay,k+1,vpool=pool,encoding=EncType.seqcounter).clauses)
    left=seconds-(time.monotonic()-start)
    info=dict(nodes=len(graph),terms=len(terms),producers=sum(len(x) for x in graph.values()),clauses=len(clauses),variables=pool.top)
    if left<=0:return None,dict(info,status='build-timeout')
    with Solver(name='glucose4',bootstrap_with=clauses) as s:
        timer=threading.Timer(left,s.interrupt);timer.start()
        try:ans=s.solve_limited(expect_interrupt=True)
        finally:timer.cancel();s.clear_interrupt()
        if ans is not True:return None,dict(info,status='unsat' if ans is False else 'unknown')
        selected={x for x in s.get_model() if x>0}
    chosen=[v for v,z in tv.items() if z in selected]
    assert chosen
    gates=[];wires={v:i for i,v in enumerate(inputs)}
    def emit(v):
        if v in wires:return wires[v]
        z=next(z for z in choices[v] if z in selected)
        o,a,b=pv[z];ia,ib=emit(a),emit(b)
        wires[v]=len(inputs)+len(gates);gates.append((o,ia,ib))
        return wires[v]
    outs=[emit(v) for v in chosen]
    x=outs[0]
    for y in outs[1:]:
        o=len(inputs)+len(gates);gates.append((op,x,y));x=o
    assert len(gates)<=k
    assert sc.evaluate(inputs,gates,full)[x]==t
    assert not mono or all(o!=2 for o,a,b in gates)
    return (gates,x),dict(info,status='found',cost=len(gates))

def benchmark(catalogue,out,seconds,per,depth):
    from missions.pnp.lbcert.generators.readback_matrix import gen as rb
    a=json.loads(catalogue.read_text());cases=[]
    for q in a:
        r=rb.parse(q.get('statement',''))
        if r:
            _,n,m,k,t,mode=r[0]
            if n==m and n<=6:cases.append((q['id'],n,k,t,mode=='Monotone2'))
    end=time.monotonic()+seconds;res=[]
    seen=set()
    for gid,n,k,t,mono in cases:
        d=min(depth,4 if n==6 else depth)
        key=(n,mono,d)
        if key not in seen:
            st=time.monotonic();index=producer_index(n,mono,d,1,48);seen.add(key)
            print("index",key,len(index),sum(len(x) for x in index.values()),"seconds",time.monotonic()-st,flush=True)
        row=dict(gid=gid,n=n,k=k,table=t,mono=mono,attempts=[])
        for mode in ('or','and'):
            left=end-time.monotonic()
            if left<=0:break
            st=time.monotonic()
            sol,info=solve(n,t,k,mono,min(depth,4 if n==6 else depth),min(left,per),41,mode)
            row['attempts'].append(dict(mode=mode,seconds=time.monotonic()-st,**info))
            if sol:row['witness']=sol;break
        res.append(row)
        out.write_text(json.dumps(res,indent=2)+'\n')
        print(gid,row['attempts'],flush=True)
        if time.monotonic()>=end:break
    print('final',len(res),sum('witness' in r for r in res),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('catalogue',type=Path);p.add_argument('output',type=Path);p.add_argument('--seconds',type=float,default=360);p.add_argument('--per',type=float,default=8);p.add_argument('--depth',type=int,default=4)
    a=p.parse_args();benchmark(a.catalogue,a.output,a.seconds,a.per,a.depth)
