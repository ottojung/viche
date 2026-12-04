"""Finite-search base lemmas plus gate elimination. Static proof source only."""
import hashlib,re
from pathlib import Path
from missions.pnp import validate,value,value_research
from missions.pnp.lbcert.research.residual5.library import ge,b,default
from missions.pnp.lbcert.research.value_factor.factoring import replay

HERE=Path(__file__).resolve().parent
GEN=HERE.parents[1]/'generators'
TEMPLATE=GEN/'pm3lower/template.lean'
MONO=HERE.parent/'nonmono6/helpers.lean'
TEMPLATE_SHA='048bc115db296b128cd4c7630049e996ce0e20710f9aa37e09aa69080c6510b5'
MONO_SHA='1966e6ec9b1db014714409df2614e9c11e5e8e603a7cfd59699b8fcf2328c28e'

def pinned(path,sha):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError('template pin changed')
    return raw.decode()

def lemma_only(src):
    return re.sub(r'(?m)^(\s*)(private |protected )?theorem\b',r'\1\2lemma',src)

def prefix(root):
    s=pinned(TEMPLATE,TEMPLATE_SHA)
    if s.count('end Compile')!=1:raise ValueError('template shape changed')
    s=s.split('end Compile')[0]+'end Compile\n'
    return lemma_only(s.replace(ge.SOURCE,root))

class Emitter:
    def __init__(self,n,negative=False,lib=None,planner=None):
        self.n=n;self.neg=negative;self.lib=lib or default();self.names={};self.lines=[]
        self.last=(1<<n)-1;self.bases=0;self.base_nodes=0;self.planner=planner
    def dec(self,head,proof):
        self.lines.append('set_option maxRecDepth 100000 in\nset_option maxHeartbeats 0 in\nlemma '+head+' := '+proof+'\n')
    def emit(self,f,need=None):
        B,plan=self.lib.lower(f)
        if self.planner:
            B=B if need is None else need
            _,plan=self.planner.plan(f,B)
        key=(f,B)
        if key in self.names:return self.names[key]
        kind=plan[0]
        v='v'+str(len(self.names)+1);self.names[key]=v
        expr=ge.expression(f)
        if self.neg:expr='!('+expr+')'
        self.lines.append(f'def {v} : BF {self.n} := fun x => {expr}\n')
        if kind=='zero':
            self.lines.append(f'lemma {v}_lb : LB {v} 0 := fun t _ => Nat.zero_le t\n')
            return v
        if kind=='base':
            self.bases+=1
            row,_=self.lib.find(f);baseB=row['bound'];self.base_nodes+=row['nodes']
            pairs=self.lib.pairs(f,self.neg)
            os=[a for a,z in pairs];zs=[z for a,z in pairs]
            proof=(f'base {v} {zs[0]} {zs[1:]} {os} 1 {baseB-2} '
                   '(by decide) (by decide +kernel) (by decide +kernel) (by decide +kernel) '
                   '(by\n    intro i hi\n    interval_cases i\n    decide +kernel)')
            if baseB>B:proof=f'LB_mono ({proof}) (by decide)'
            self.dec(f'{v}_lb : LB {v} {B}',proof)
            return v
        if self.planner:
            if kind=='one':kids=[(plan[1],plan[2],plan[3])]
            elif kind=='two':kids=[(plan[1],False,plan[2]),(plan[1],True,plan[2])]
            elif kind=='three':kids=list(plan[1])
            else:raise ValueError('unknown lower plan')
        else:
            if kind=='one':kids0=[(plan[1],plan[2])]
            elif kind=='two':kids0=[(plan[1],False),(plan[1],True)]
            elif kind=='three':kids0=self.lib.chosen(f,B)
            else:raise ValueError('unknown lower plan')
            kids=[(i,c,self.lib.lower(b.rest(f,i,c))[0]) for i,c in kids0]
        refs={}
        for i,c,bound in kids:
            g=b.rest(f,i,c);w=self.emit(g,bound)
            eq=v+'_'+str(i)+'_'+ge.boollit(c)
            self.dec(eq+' : rs '+v+' '+str(i)+' '+ge.boollit(c)+' = '+w,'by funext x; revert x; decide +kernel')
            refs[i,c]=(eq,w,bound)
        def ref(ic,cap=None):
            eq,w,k=refs[ic];r=f'({eq}.symm ▸ {w}_lb)'
            if cap is not None and cap<k:r=f'(LB_mono {r} (by decide))'
            return r
        if kind=='one':
            i,c=plan[1:3]
            proof=f'rule1 {v} {i} {ge.boollit(c)} {B-1} {ge.dependency(f,i)} 0 {self.last} (by decide +kernel) (by decide +kernel) '+ref((i,c))
        elif kind=='two':
            i=plan[1];k=B-2
            proof=f'rule2 {v} {i} {k} {ge.dependency(f,i)} 0 {self.last} 0 {self.last} (by decide +kernel) (by decide +kernel) (by decide +kernel) '+ref((i,False),k)+' '+ref((i,True),k)
        else:
            mask=b.active(f);i,j=b.indices(mask)[:2]
            vs=', '.join(f'({a}, {ge.boollit(c)}, {refs[a,c][2]})' for a,c,_ in kids)
            arms='\n'.join('    · exact '+ref(ic) for ic in refs)
            destruct=' | '.join(['rfl']*len(kids))
            proof=(f'rule3B {v} {B} (fun i : Fin {self.n} => (({mask} : ℕ).testBit i.val)) (by decide +kernel)\n'
                   f'    ⟨{i}, {j}, by decide +kernel⟩ [{vs}] (by\n'
                   '    intro e he\n    simp only [List.mem_cons, List.not_mem_nil, or_false] at he\n'
                   f'    rcases he with {destruct}\n{arms}) (by decide +kernel)')
        self.dec(f'{v}_lb : LB {v} {B}',proof)
        return v

BINARY_LT="""lemma binary_lt (gs : List Gate) (h : ∃ g ∈ gs, g.op = GateOp.not) : bc gs < gs.length := by
  obtain ⟨g, mem, op⟩ := h
  exact (List.length_filter_lt_length_iff_exists (p := isBinary)).mpr
    ⟨g, mem, by simp [isBinary, op]⟩
"""

def common(root,t,n,w,body,lib=None,negative=False,need=None,optimized=True):
    lib=lib or default()
    B,f,paid=lib.bound(t,n);g,o=w
    if paid!=negative or not replay(t,n,g,o):raise ValueError('witness or polarity')
    if need is not None:
        if not 0<=need<=B:raise ValueError('requested bound unavailable')
        B=need
    if B<=b.lower(f)[0]:raise ValueError('not a residual improvement')
    from missions.pnp.lbcert.research.residual5.planner import Planner
    # A greedy weighted cover is not always cheaper after DAG sharing.
    # Compare complete emitted plans and retain the smaller finite-search
    # cost, then the shorter source as a deterministic tie-breaker.
    baseline=Emitter(n,negative,lib);bv=baseline.emit(f)
    maxB=lib.lower(f)[0]
    if optimized:
        em=Emitter(n,negative,lib,Planner(lib));v=em.emit(f,B)
        if (baseline.base_nodes,sum(map(len,baseline.lines))) < (em.base_nodes,sum(map(len,em.lines))):
            em,v,B=baseline,bv,maxB
    else:
        em,v,B=baseline,bv,maxB
    if not em.bases:raise ValueError('no residual base used')
    gl=', '.join('⟨GateOp.'+op+', ['+', '.join(map(str,args))+']⟩' for op,args in g)
    src=prefix(root)+'\n-- Adapted from public merged L-meta-27460, Apache-2.0.\n'
    src+='\n'.join(em.lines)+f"""
def target : BF {n} := fun x => {body}

set_option maxRecDepth 100000 in
set_option maxHeartbeats 0 in
lemma targetEq : ∀ x, {v} x = target x := by decide +kernel

def targetWitness : Circuit := ⟨[{gl}], {o}⟩

set_option maxRecDepth 100000 in
set_option maxHeartbeats 0 in
lemma witness_ok : ∀ x : Fin {n} → Bool, targetWitness.eval (List.ofFn x) = target x := by decide +kernel

{BINARY_LT}
"""
    return src,v,B

def build_value(packet,n,w,lib=None):
    lib=lib or default();p=value.packet(packet);t=value_research.table_of(p,n)
    B,f,paid=lib.bound(t,n);k=B+paid
    if len(w[0])!=k:raise ValueError('not exact')
    concrete=value.concrete(p,k)
    meta=dict(id=p['id'],file=concrete['path'],module=concrete['module'],
              statement=concrete['statement'],imports=p['imports'])
    root=meta['module']+'_aux'
    src,v,B=common(root,t,n,w,f'({t} : ℕ).testBit (tableIndex x)',lib,bool(paid))
    if paid:
        mono=pinned(MONO,MONO_SHA).split('\nlemma impossible ',1)[0]
        src+='\n'+mono.replace('namespace PEqualNP.Outside._AUX_','namespace Mono',1)+'\nend Mono\n'
    lower=f"""lemma lower (s : ℕ) (h : HasCircuitSize {n} target s) : {k} ≤ s := by
  obtain ⟨C, fits, size, computes⟩ := h
  have hb := bound_of_LB {v} {B} {v}_lb C.gates C.output (fun g hg => fits g hg)
    (fun x => (computes x).trans (targetEq x).symm)
  change C.gates.length ≤ s at size
"""
    if paid:
        lower+="""  have hn : ∃ g ∈ C.gates, g.op = GateOp.not := by
    by_contra hnot
    have hm : Monotone2 C := by
      intro g hg
      obtain ⟨hop, hcap⟩ := fits g hg
      rcases hop with ha | ho | hn
      · exact ⟨Or.inl ha, hcap⟩
      · exact ⟨Or.inr ho, hcap⟩
      · exact (hnot ⟨g, hg, hn⟩).elim
    have hmono := Mono.eval_mono C hm (fun _ => false) (fun _ => true) (by simp)
    have h0 : target (fun _ => false) = true := by decide
    have h1 : target (fun _ => true) = false := by decide
    rw [computes, computes, h0, h1] at hmono
    exact Bool.false_ne_true (hmono rfl)
  have hl := binary_lt C.gates hn
"""
    else:
        lower+="  have hl : bc C.gates ≤ C.gates.length := List.length_filter_le _ _\n"
    src+=lower+f"""  omega

lemma upper : HasCircuitSize {n} target {k} := by
  exact ⟨targetWitness, by simp [FanInTwo, targetWitness], by decide, witness_ok⟩

end {root}

theorem {meta['module']} : {meta['statement']} := by
  exact ⟨{root}.upper, {root}.lower⟩
"""
    raw=src.encode()
    return meta,raw,validate.validate(meta,raw)
