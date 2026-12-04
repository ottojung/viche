"""Translate arbitrary full truth table lower-bound plans into Lean source.
The existing rule1/rule2/rule3B and finite reflection base are reused.
Uncompiled source, NOT an accepted proof or a check receipt.
Contraction-only numerical improvements are intentionally excluded."""
import itertools,json,hashlib,re
from pathlib import Path
from general_core import full,active,compress,masks,orbit
from targeted import norm
from general_bounds import Bounds
ROOT=Path(__file__).resolve().parents[5]
TEMPLATE=ROOT/'missions/pnp/lbcert/generators/pm3lower/template.lean'
SHA='048bc115db296b128cd4c7630049e996ce0e20710f9aa37e09aa69080c6510b5'
def restrict(t,n,i,b):
    return sum((t>>((r&~(1<<i))|(b<<i))&1)<<r for r in range(1<<n))
def dependency(t,n,i):
    return next(r for r in range(1<<n) if not r>>i&1 and (t>>r^t>>(r|1<<i))&1)
def different(t,n):
    a=next(r for r in range(1<<n) if t>>r&1)
    b=next(r for r in range(1<<n) if not t>>r&1)
    return a,b
def boollit(c):return 'true' if c else 'false'
class Emitter:
    def __init__(self,n,lib,extra=()):
        self.n=n;self.B=Bounds(lib);self.names={};self.lines=[];self.bases=[]
        for r in extra:
            if r['status']!='none':continue
            m=r['n']
            for z in orbit(r['table'],m):
                _,z=norm(z,m)
                self.B.extra[m,z]=max(self.B.extra.get((m,z),0),r['bound_tested']+1)
    def dec(self,head,body):
        self.lines.append('set_option maxRecDepth 100000 in\nset_option maxHeartbeats 0 in\nlemma '+head+' := '+body+'\n')
    def bound(self,t):return self.B.solve(t,self.n,1)[0]
    def base(self,t,k,name):
        vs=active(t,self.n)
        # Enumerate the essential cube, keeping inactive coordinates zero.
        rows=[sum((r>>j&1)<<i for j,i in enumerate(vs)) for r in range(1<<len(vs))]
        # Adjacent opposite-label pairs force the most useful separations.
        # All pairs are checked by the emitted Lean proof; native cost is
        # only a screen. Full replay of the original circuit is separate.
        pairs=[(x,x|(1<<i)) if not t>>x&1 else (x|(1<<i),x)
               for x in rows for i in vs if not x>>i&1 and (t>>x^t>>(x|(1<<i)))&1]
        assert pairs and all(not t>>z&1 and t>>o&1 for z,o in pairs)
        zs=[z for z,o in pairs];os=[o for z,o in pairs]
        self.bases.append(dict(name=name,table=t,active=vs,bound=k,zero=zs,one=os))
        return (f'base {name} {zs[0]} {zs[1:]} {os} 1 {k-2} '
                '(by decide) (by decide +kernel) (by decide +kernel) (by decide +kernel) '
                '(by\n    intro i hi\n    interval_cases i\n    decide +kernel)')
    def emit(self,t,need=None):
        n=self.n;k=self.bound(t) if need is None else need
        assert 0<=k<=self.bound(t)
        key=t,k
        if key in self.names:return self.names[key]
        name='v'+str(len(self.names)+1);self.names[key]=name
        vs=active(t,n);R={(i,c):restrict(t,n,i,c) for i in vs for c in (0,1)}
        A={ic:self.bound(q) for ic,q in R.items() if q not in (0,full(n))}
        self.lines.append(f'def {name} : BF {n} := fun x => ({t} : Nat).testBit (tableIndex x)\n')
        if k==0:
            self.dec(f'{name}_lb : LB {name} 0','fun t _ => Nat.zero_le t');return name
        # Prefer exact restriction rules over expensive base reflection.
        one=next((ic for ic,b in A.items() if b>=k-1),None)
        two=next((i for i in vs if A.get((i,0),-1)>=k-2 and A.get((i,1),-1)>=k-2),None) if k>=2 else None
        cases=list((i,j,s,u) for i,j in itertools.combinations(vs,2) for s,u in itertools.product((0,1),repeat=2))
        def covers(ic,x):
            i,c=ic;a,b,s,u=x
            if i==b:a,b,s,u=b,a,u,s
            return i==a and i in active(R[b,1-u],n) and A[ic]+(3 if c!=s else 2)>=k
        supported={ic:{x for x in cases if covers(ic,x)} for ic in A}
        covered=set().union(*supported.values()) if supported else set()
        refs={}
        def child(ic,kid):
            i,c=ic;w=self.emit(R[ic],kid);eq=name+'_'+str(i)+'_'+boollit(c)
            self.dec(f'{eq} : rs {name} {i} {boollit(c)} = {w}','by funext x; revert x; decide +kernel')
            refs[ic]=(eq,w,kid)
            return f'({eq}.symm ▸ {w}_lb)'
        if one is not None:
            i,c=one;aa,bb=different(R[one],n);ref=child(one,k-1)
            proof=f'rule1 {name} {i} {boollit(c)} {k-1} {dependency(t,n,i)} {aa} {bb} (by decide +kernel) (by decide +kernel) {ref}'
        elif two is not None:
            i=two;a,b=different(R[i,0],n);c,d=different(R[i,1],n)
            x=child((i,0),k-2);y=child((i,1),k-2)
            proof=f'rule2 {name} {i} {k-2} {dependency(t,n,i)} {a} {b} {c} {d} (by decide +kernel) (by decide +kernel) (by decide +kernel) {x} {y}'
        elif cases and set(cases)==covered:
            pending=set(cases);chosen=[]
            while pending:
                ic=max(supported,key=lambda z:len(supported[z]&pending))
                hit=supported[ic]&pending;assert hit;pending-=hit
                chosen.append(ic)
            for ic in chosen:
                child(ic,A[ic])
            mask=sum(1<<i for i in vs);i,j=vs[:2]
            entries=', '.join(f'({a}, {boollit(c)}, {refs[a,c][2]})' for a,c in refs)
            arms='\n'.join('    · exact ('+eq+'.symm ▸ '+w+'_lb)' for eq,w,_ in refs.values())
            destruct=' | '.join(['rfl']*len(refs))
            proof=(f'rule3B {name} {k} (fun i : Fin {n} => (({mask} : Nat).testBit i.val)) (by decide +kernel)\n'
                   f'    ⟨{i}, {j}, by decide +kernel⟩ [{entries}] (by\n'
                   '    intro e he\n    simp only [List.mem_cons, List.not_mem_nil, or_false] at he\n'
                   f'    rcases he with {destruct}\n{arms}) (by decide +kernel)')
        else:
            if k<2:raise ValueError('no available small-bound derivation')
            proof=self.base(t,k,name)
        self.dec(f'{name}_lb : LB {name} {k}',proof)
        return name

def emit(t,n,lib,name,extra=()):
    raw=TEMPLATE.read_bytes();assert hashlib.sha256(raw).hexdigest()==SHA
    src=raw.decode().split('end Compile')[0]+'end Compile\n'
    src=src.replace('PEqualNP.Outside.L_meta_27460',name)
    src=re.sub(r'(?m)^(\s*)(private |protected )?theorem\b',r'\1\2lemma',src)
    E=Emitter(n,lib,extra);v=E.emit(t);B=E.bound(t)
    out=src+'\n-- Uncompiled lower-bound research; derived from public merged L-meta-27460.\n'+'\n'.join(E.lines)+f'''
lemma binary_floor (C : Circuit) (fan : FanInTwo C)
    (he : ∀ x : Fin {n} → Bool, C.eval (List.ofFn x) = ({t} : Nat).testBit (tableIndex x)) :
    {B} ≤ bc C.gates := by
  exact bound_of_LB {v} {B} {v}_lb C.gates C.output (fun g hg => fan g hg) he

end {name}
'''
    return out,dict(bound=B,nodes=len(E.names),bases=E.bases)
if __name__=='__main__':
    lib=json.load(open('binary-live.json'));rows=json.load(open('general-bounds.json'))['rows']
    meta=[]
    for r in sorted(rows,key=lambda x:x['upper_hub']-x['contract'])[:3]:
        ns='PEqualNP.GeneralBinaryResearch.'+r['id'].replace('-','_')
        text,info=emit(r['table'],6,lib,ns)
        p=Path(r['id']+'-binary-draft.lean');p.write_text(text)
        info.update(id=r['id'],file=str(p),bytes=len(text.encode()))
        meta.append(info)
        print(r['id'],info['bound'],info['nodes'],len(info['bases']),info['bytes'],'UNCOMPILED')
    Path('binary-draft-metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
