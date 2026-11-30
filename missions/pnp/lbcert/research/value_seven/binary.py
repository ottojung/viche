"""Seven-input exact values via binary-gate elimination and a paid NOT.

The checked upstream rules count AND/OR gates even with arbitrary free
complemented wires. A decreasing nonconstant function additionally needs
at least one actual NOT. Research-only static emission; no compiler.
"""
import argparse,hashlib,json,re,sys
from pathlib import Path
from census7 import HERE,FULL,audit
from emit7 import bind
from missions.pnp import validate
from missions.pnp.lbcert.generators.gateelim import gen as ge

N=7
# Import the monotonicity lemmas under a separate nested namespace, so the
# gate-elimination compiler's run/step/compile names cannot collide.
MONO=HERE.parent/'nonmono6'/'helpers.lean'

class Emitter:
    def __init__(self, negated=True):
        self.names={};self.lines=[];self.negated=negated
    def dec(self,head,body):
        self.lines.append('set_option maxRecDepth 100000 in\nset_option maxHeartbeats 0 in\nlemma '+head+' := '+body+'\n')
    def emit(self,f):
        if f in self.names:return self.names[f]
        B,plan=ge.bounds.lower(f);v='v'+str(len(self.names)+1)
        self.names[f]=v
        expr=ge.expression(f)
        if self.negated:expr='!('+expr+')'
        self.lines.append(f'def {v} : BF 7 := fun x => {expr}\n')
        kind=plan[0]
        if kind=='zero':
            self.lines.append(f'lemma {v}_lb : LB {v} 0 := fun t _ => Nat.zero_le t\n')
            return v
        if kind=='one':kids=[(plan[1],plan[2])]
        elif kind=='two':kids=[(plan[1],False),(plan[1],True)]
        else:kids=ge.chosen(f,B)
        refs={}
        for i,c in kids:
            g=ge.bounds.rest(f,i,c);w=self.emit(g);b=ge.bounds.lower(g)[0]
            eq=v+'_'+str(i)+'_'+ge.boollit(c)
            self.dec(eq+' : rs '+v+' '+str(i)+' '+ge.boollit(c)+' = '+w,'by funext x; revert x; decide +kernel')
            refs[i,c]=(eq,w,b)
        def ref(ic,cap=None):
            eq,w,b=refs[ic];r=f'({eq}.symm ▸ {w}_lb)'
            if cap is not None and cap<b:r=f'(LB_mono {r} (by decide))'
            return r
        if kind=='one':
            _,i,c=plan
            proof=f'rule1 {v} {i} {ge.boollit(c)} {B-1} {ge.dependency(f,i)} 0 127 (by decide +kernel) (by decide +kernel) '+ref((i,c))
        elif kind=='two':
            i=plan[1];b=B-2
            proof=f'rule2 {v} {i} {b} {ge.dependency(f,i)} 0 127 0 127 (by decide +kernel) (by decide +kernel) (by decide +kernel) '+ref((i,False),b)+' '+ref((i,True),b)
        else:
            mask=ge.bounds.active(f);i,j=ge.bounds.indices(mask)[:2]
            vs=', '.join(f'({a}, {ge.boollit(c)}, {refs[a,c][2]})' for a,c in kids)
            arms='\n'.join('    · exact '+ref(ic) for ic in kids)
            destruct='rfl' if len(kids)==1 else ' | '.join(['rfl']*len(kids))
            proof=(f'rule3B {v} {B} (fun i : Fin 7 => (({mask} : ℕ).testBit i.val)) (by decide +kernel)\n'
                   f'    ⟨{i}, {j}, by decide +kernel⟩ [{vs}] (by\n'
                   '    intro e he\n    simp only [List.mem_cons, List.not_mem_nil, or_false] at he\n'
                   f'    rcases he with {destruct}\n{arms}) (by decide +kernel)')
        self.dec(v+'_lb : LB '+v+' '+str(B),proof)
        return v

def build(q):
    t=q['table']
    if not 0<t<FULL:raise ValueError('not a nonconstant table')
    def increasing(m):
        return not any(m>>x&1 and not m>>(x|1<<i)&1 for x in range(128) for i in range(7))
    negated=increasing(FULL^t)
    m=FULL^t if negated else t
    if not increasing(m):raise ValueError('not an increasing or decreasing table')
    terms=ge.bounds.normalize(x for x in range(128) if m>>x&1)
    B,_=ge.bounds.lower(terms);k=B+int(negated)
    if q['upper']!=k:raise ValueError('upper does not meet binary plus NOT lower')
    meta=bind(q,k);root=meta['module']+'_aux'
    g,o=q['witness']
    if len(g)!=k or not audit(t,g,o):raise ValueError('upper replay failed')
    source=ge.checked('rules.lean',ge.RULES_SHA).replace(ge.SOURCE,root)
    source=re.sub(r'(?m)^theorem ', 'lemma ',source)
    # Only the generic monotonicity bridge, not an instance-specific proof.
    if hashlib.sha256(MONO.read_bytes()).hexdigest()!='1966e6ec9b1db014714409df2614e9c11e5e8e603a7cfd59699b8fcf2328c28e':
        raise ValueError('monotonicity helper pin changed')
    mono=MONO.read_text().split('\nlemma impossible ',1)[0]
    if not mono.startswith('namespace PEqualNP.Outside._AUX_') or 'lemma eval_mono' not in mono:
        raise ValueError('monotonicity helper shape')
    mono=mono.replace('namespace PEqualNP.Outside._AUX_', 'namespace Mono',1)+'\nend Mono\n'
    em=Emitter(negated);v=em.emit(terms)
    gl=', '.join('⟨GateOp.'+op+', ['+', '.join(map(str,args))+']⟩' for op,args in g)
    if negated:
        lower_body=f"""lemma binary_lt (gs : List Gate) (h : ∃ g ∈ gs, g.op = GateOp.not) : bc gs < gs.length := by
  obtain ⟨g, mem, op⟩ := h
  exact (List.length_filter_lt_length_iff_exists (p := isBinary)).mpr
    ⟨g, mem, by simp [isBinary, op]⟩

lemma lower (s : Nat) (h : HasCircuitSize 7 target s) : {k} ≤ s := by
  obtain ⟨C, hfan, hsize, he⟩ := h
  have hn : ∃ g ∈ C.gates, g.op = GateOp.not := by
    by_contra hnot
    have hm : Monotone2 C := by
      intro g hg
      obtain ⟨hop, hcap⟩ := hfan g hg
      rcases hop with ha | ho | hn
      · exact ⟨Or.inl ha, hcap⟩
      · exact ⟨Or.inr ho, hcap⟩
      · exact (hnot ⟨g, hg, hn⟩).elim
    have hmono := Mono.eval_mono C hm (fun _ => false) (fun _ => true) (by simp)
    have h0 : target (fun _ => false) = true := by decide
    have h1 : target (fun _ => true) = false := by decide
    rw [he, he, h0, h1] at hmono
    exact Bool.false_ne_true (hmono rfl)
  have hb := bound_of_LB {v} {B} {v}_lb C.gates C.output (fun g hg => hfan g hg)
    (fun x => (he x).trans (targetEq x).symm)
  have hl := binary_lt C.gates hn
  change C.gates.length ≤ s at hsize
  omega
"""
    else:
        mono=''
        lower_body=f"""
lemma lower (s : Nat) (h : HasCircuitSize 7 target s) : {k} ≤ s := by
  obtain ⟨C, hfan, hsize, he⟩ := h
  have hb := bound_of_LB {v} {B} {v}_lb C.gates C.output (fun g hg => hfan g hg)
    (fun x => (he x).trans (targetEq x).symm)
  have hc : bc C.gates ≤ C.gates.length := List.length_filter_le _ _
  change C.gates.length ≤ s at hsize
  omega
"""
    tail=f"""
{mono}
{chr(10).join(em.lines)}
def target : BF 7 := fun x => ({t} : ℕ).testBit (tableIndex x)

set_option maxRecDepth 100000 in
set_option maxHeartbeats 0 in
lemma targetEq : ∀ x, {v} x = target x := by decide +kernel

{lower_body}

def targetWitness : Circuit := ⟨[{gl}], {o}⟩

set_option maxRecDepth 100000 in
set_option maxHeartbeats 0 in
lemma upper : HasCircuitSize 7 target {k} := by
  refine ⟨targetWitness, by simp [FanInTwo, targetWitness], by decide, ?_⟩
  decide +kernel

end {root}

theorem {meta['module']} : {meta['statement']} := by
  exact ⟨{root}.upper, {root}.lower⟩
"""
    data=(source+'\n'+tail).encode()
    return meta,data,validate.validate(meta,data)

def main():
    p=argparse.ArgumentParser();p.add_argument('results',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    d=json.loads(a.results.read_text());out=[]
    for q in d['rows']:
        if q.get('upper') is None or q.get('polarity') not in ([1]*7,[0]*7):continue
        try:
            m,data,digest=build(q);f=a.out/Path(m['file']).name;f.write_bytes(data)
            out.append(dict(gid=q['gid'],k=q['upper'],digest=digest,bytes=len(data),file=str(f)))
            print(q['gid'],'static',q['upper'],len(data),digest[:12],flush=True)
        except (ValueError,validate.InvalidCandidate) as e:
            if 'upper does not meet' not in str(e):print(q['gid'],'refused',str(e)[:240],flush=True)
    (a.out/'results.json').write_text(json.dumps(out,indent=2)+'\n')
    print('static',len(out),flush=True)
if __name__=='__main__':main()
