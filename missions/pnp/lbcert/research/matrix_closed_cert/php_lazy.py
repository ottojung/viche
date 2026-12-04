"""Restricted proof DAG minimization using exact closure and valid lazy cuts."""
import json,time,sys
from pathlib import Path
from pysat.solvers import Cadical195
from pysat.card import CardEnc,EncType
from pysat.formula import IDPool
def solve(data,bound,seconds=180):
    cs=[tuple(c) for c in data['clauses']];ax=set(data['axioms']);root=cs.index((0,0));n=len(cs)
    vp=IDPool();sel=[vp.id(('c',i)) for i in range(n)]
    E=[[] for _ in cs];cnf=[]
    for i in range(n):
        if i in ax:
            cnf.append([sel[i]]);continue
        for a,b,v in data['edges'][i]:
            e=vp.id(('e',i,a,b));E[i].append((e,a,b,v))
            cnf.extend([[-e,sel[i]],[-e,sel[a]],[-e,sel[b]]])
        cnf.append([-sel[i]]+[e for e,a,b,v in E[i]])
    cnf.append([sel[root]])
    cnf+=CardEnc.atmost(lits=[sel[i] for i in range(n) if i not in ax],bound=bound-len(ax),vpool=vp,encoding=EncType.seqcounter).clauses
    print('bound',bound,'vars',vp.top,'clauses',len(cnf),flush=True)
    start=time.monotonic();cuts=0
    with Cadical195(bootstrap_with=cnf) as s:
        while time.monotonic()-start<seconds:
            s.conf_budget(30000);r=s.solve_limited()
            if r is False:return dict(status='pool-unsat',cuts=cuts,seconds=time.monotonic()-start)
            if r is None:
                print('conflict limit',cuts,round(time.monotonic()-start,2),flush=True);continue
            model=set(s.get_model());selected={i for i in range(n) if sel[i] in model};reach=set(ax);parents={}
            while True:
                before=len(reach)
                for i in selected-reach:
                    for e,a,b,v in E[i]:
                        if a in reach and b in reach:
                            reach.add(i);parents[i]=(a,b,v);break
                if before==len(reach):break
            if root in reach:
                out=[];seen={}
                def visit(i):
                    if i in seen:return seen[i]
                    if i in ax:h=None
                    else:
                        a,b,v=parents[i];ia,ib=visit(a),visit(b);p,q=cs[a];r,s=cs[b];m=1<<v
                        assert ((p&s)|(r&q))==m and cs[i]==((p|r)&~m,(q|s)&~m)
                        h=[ia,ib,v]
                    seen[i]=len(out);out.append(dict(clause=cs[i],hint=h));return seen[i]
                visit(root);assert len(out)<=bound
                print('FOUND',len(out),cuts,flush=True)
                return dict(status='found',length=len(out),proof=out,cuts=cuts,seconds=time.monotonic()-start)
            U=selected-reach
            incoming=[e for i in U for e,a,b,v in E[i] if a not in U and b not in U]
            # Any selected derivable member of U needs an incoming selected
            # edge into U. This is a necessary condition of acyclic proofs.
            # The mandatory root is in U on every failed model.
            s.add_clause(incoming);cuts+=1
            if cuts%50==0:print('cuts',cuts,'reachable',len(reach),'unreachable',len(U),'seconds',round(time.monotonic()-start,2),flush=True)
    return dict(status='unknown',cuts=cuts,seconds=time.monotonic()-start)
if __name__=='__main__':
    b=int(sys.argv[1]);d=json.load(open('php-pool.json'));r=solve(d,b,float(sys.argv[2]))
    Path('php-lazy-'+str(b)+'.json').write_text(json.dumps(r,indent=2)+'\n')
