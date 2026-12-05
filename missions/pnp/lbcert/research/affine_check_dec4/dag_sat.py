"""Bounded SAT selection of full symmetry palette with lazy cycle cuts.
A selected derivation is not evidence until independently replayed.
UNSAT is restricted to this finite palette, not unrestricted resolution.
"""
import collections,json,sys,time
from pathlib import Path
from pysat.card import ITotalizer,CardEnc,EncType
from pysat.solvers import Cadical195
R=Path(__file__).resolve().parent.parent/'weighted_mixed_dec3/bphp'
sys.path.insert(0,str(R))
from orbit_palette import build,A,base
from bphp_drup import audit
def cycle(hint,axioms,root):
    color={};stack=[];pos={}
    def walk(v):
        if v in axioms:return None
        if color.get(v)==1:return stack[pos[v]:]
        if color.get(v)==2:return None
        color[v]=1;pos[v]=len(stack);stack.append(v)
        for u in hint[v][1:3]:
            q=walk(u)
            if q:return q
        stack.pop();color[v]=2;return None
    return walk(root)
def main():
    st=time.monotonic();secs=float(sys.argv[1]);best=int(sys.argv[2]);C,E,ix=build()
    root=ix[frozenset()];ax={ix[a] for a in A};nv=len(C);cnf=[];ev={};parents=collections.defaultdict(list)
    for i,e in enumerate(E):
        if i in ax:continue
        vs=[]
        for a,b,v in sorted(e):
            nv+=1;vs.append(nv);ev[nv]=(i,a,b,v)
            cnf.extend([[-nv,i+1],[-nv,a+1],[-nv,b+1]])
            parents[a].append(nv);parents[b].append(nv)
        cnf.append([-(i+1),*vs])
        if len(vs)>1:
            enc=CardEnc.atmost(vs,1,top_id=nv,encoding=EncType.seqcounter)
            nv=enc.nv;cnf.extend(enc.clauses)
    cnf.append([root+1])
    # All original clauses are necessary: BPHP(5,2) is minimally unsatisfiable.
    # Recheck directly over its ten variables before imposing the units.
    full=(1<<1024)-1
    masks={}
    for a in A:
        masks[a]=sum(1<<x for x in range(1024) if not any(bool(x&(1<<(abs(v)-1)))==(v>0) for v in a))
    for a in A:
        cov=0
        for b in A-{a}:cov|=masks[b]
        assert cov!=full
        cnf.append([ix[a]+1])
    # Every selected node except root must be used as a premise.
    for i in range(len(C)):
        if i!=root:cnf.append([-(i+1),*parents[i]])
    with ITotalizer(lits=list(range(1,len(C)+1)),ubound=best,top_id=nv) as t:
        cnf.extend(t.cnf.clauses);print('CNF',t.top_id,len(cnf),'palette',len(C),'edges',len(ev),flush=True)
        cuts=0;calls=0
        with Cadical195(bootstrap_with=cnf) as s:
            while time.monotonic()-st<secs:
                s.conf_budget(10000);r=s.solve_limited(assumptions=[-t.rhs[best-1]]);calls+=1
                if r is False:print('RESTRICTED UNSAT',best-1,flush=True);break
                if r is None:
                    if calls%20==0:print('progress',calls,cuts,best,round(time.monotonic()-st,1),flush=True)
                    continue
                hint={i:(q,a,b,v) for q in s.get_model() if q in ev for i,a,b,v in [ev[q]]}
                q=cycle(hint,ax,root)
                if q:
                    s.add_clause([-hint[i][0] for i in q]);cuts+=1;continue
                seen=set();seq=[]
                def visit(i):
                    if i in seen:return
                    if i not in ax:
                        _,a,b,v=hint[i];visit(a);visit(b)
                    seen.add(i);seq.append(i)
                visit(root);mp={i:j for j,i in enumerate(seq)}
                proof=[]
                for i in seq:
                    if i in ax:h=None
                    else:
                        _,a,b,v=hint[i];h=(mp[a],mp[b],v)
                    proof.append([sorted(C[i]),h])
                assert audit(proof,5,2)==len(proof)<best
                best=len(proof);Path('sat-dag-best.json').write_text(json.dumps(dict(proof=proof,length=best),indent=2)+'\n')
                print('IMPROVED',best,calls,cuts,flush=True)
                if best<=127:break
        print('FINAL',best,calls,cuts,round(time.monotonic()-st,1),flush=True)
if __name__=='__main__':main()
