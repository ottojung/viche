"""Research-only monotone equivalence certificates using binary gate elimination.

If an audited monotone circuit has M <= B+1 gates, where B is a lower
bound on binary gates even with free NOT, every general circuit either is
already monotone or has at least B+1 gates. No search exhaustion needed.
"""
import re
import sys
import time
from pathlib import Path
from missions.pnp import validate
from missions.pnp.lbcert.generators.gateelim import gen as ge

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'value_factor'))
sys.path.insert(0,str(HERE.parent/'value_interval'))
import factoring
import rewrite
import interval

BODY=r'Nat\.testBit (?P<table>\d{1,39}) \(∑ i : Fin 7, if x i then 2 \^ \(i : ℕ\) else 0\)'
PAT=re.compile(r'∀ s : ℕ, PEqualNP\.MetaComplexity\.HasCircuitSize 7 \(fun x : Fin 7 → Bool => (?P<body>'+BODY+r')\) s → ∃ C : PEqualNP\.CircuitLowerBounds\.Circuit, PEqualNP\.MetaComplexity\.Monotone2 C ∧ C\.size ≤ s ∧ ∀ x : Fin 7 → Bool, C\.eval \(List\.ofFn x\) = (?P=body)')

def parse(statement):
    s=' '.join(statement.split())
    m=PAT.fullmatch(s)
    if not m:return None
    t=int(m['table'])
    return t if 0<t<interval.full(7) and interval.monotone(7,t) else None

def bound(t):
    f=ge.bounds.normalize(r for r in range(128) if t>>r&1)
    return ge.bounds.lower(f)[0],f

def witness(t,seconds=.7,solver=None,extra=True):
    B,_=bound(t);start=time.monotonic()
    w=factoring.synthesize(t,7,seconds=min(.15,seconds/3),trials=32)
    if w:
        w=rewrite.rewrite(7,*w,seconds=min(.12,seconds/4))
        if len(w[0])<=B+1:return w
    if not extra:return w
    left=seconds-(time.monotonic()-start)
    if left>.03:
        solver=solver or interval.Solver(width=2,interpolation=False,max_splits=5)
        other=solver.witness(7,t,seconds=left)
        if other:
            other=rewrite.rewrite(7,*other,seconds=.1)
            if w is None or len(other[0])<len(w[0]):w=other
    return w

def audit(t,gates,o):
    if type(o)!=int:return False
    for x in range(128):
        v=[bool(x>>i&1) for i in range(7)]
        for op,args in gates:
            if op not in ('and','or') or len(args)!=2 or any(type(a)!=int or not 0<=a<len(v) for a in args):return False
            v.append(v[args[0]] and v[args[1]] if op=='and' else v[args[0]] or v[args[1]])
        if not 0<=o<len(v) or v[o]!=bool(t>>x&1):return False
    return True

def build(gap,w):
    t=parse(gap['statement'])
    if t is None or not re.fullmatch(r'L-meta-\d+',gap['id']):raise ValueError('unsupported monotone statement')
    module='PEqualNP.Outside.'+gap['id'].replace('-','_')
    if gap['module']!=module or gap['file']!='lean/'+module.replace('.','/')+'.lean':raise ValueError('metadata mismatch')
    B,f=bound(t);g,o=w;M=len(g)
    if M>B+1 or not audit(t,g,o):raise ValueError('bound or witness mismatch')
    root=module+'_aux'
    src=ge.checked('rules.lean',ge.RULES_SHA).replace(ge.SOURCE,root)
    src=re.sub(r'(?m)^theorem ','lemma ',src)
    em=ge.Emitter(n=7);v=em.emit(f)
    body=PAT.fullmatch(' '.join(gap['statement'].split()))['body']
    gl=', '.join('⟨GateOp.'+op+', ['+', '.join(map(str,args))+']⟩' for op,args in g)
    tail=f"""
{chr(10).join(em.lines)}
def target : BF 7 := fun x => {body}

set_option maxRecDepth 100000 in
set_option maxHeartbeats 0 in
lemma targetEq : ∀ x, {v} x = target x := by decide +kernel

def witness : Circuit := ⟨[{gl}], {o}⟩

set_option maxRecDepth 100000 in
set_option maxHeartbeats 0 in
lemma witness_ok : ∀ x : Fin 7 → Bool, witness.eval (List.ofFn x) = target x := by
  decide +kernel

lemma binary_lt (gs : List Gate) (h : ∃ g ∈ gs, g.op = GateOp.not) : bc gs < gs.length := by
  obtain ⟨g, mem, op⟩ := h
  exact (List.length_filter_lt_length_iff_exists (p := isBinary)).mpr
    ⟨g, mem, by simp [isBinary, op]⟩

lemma solve (s : ℕ) (hs : HasCircuitSize 7 target s) :
    ∃ C : Circuit, Monotone2 C ∧ C.size ≤ s ∧ ∀ x : Fin 7 → Bool, C.eval (List.ofFn x) = target x := by
  obtain ⟨C, fits, size, computes⟩ := hs
  by_cases hn : ∃ g ∈ C.gates, g.op = GateOp.not
  · have hb := bound_of_LB {v} {B} {v}_lb C.gates C.output (fun g hg => fits g hg)
      (fun x => (computes x).trans (targetEq x).symm)
    have hl := binary_lt C.gates hn
    change C.gates.length ≤ s at size
    refine ⟨witness, by simp [Monotone2, witness], ?_, witness_ok⟩
    change {M} ≤ s
    omega
  · refine ⟨C, ?_, size, computes⟩
    intro g mem
    obtain ⟨op, cap⟩ := fits g mem
    change g.op = .and ∨ g.op = .or ∨ g.op = .not at op
    exact ⟨op.elim Or.inl (fun h => h.elim Or.inr (fun eq => (hn ⟨g, mem, eq⟩).elim)), cap⟩

end {root}

theorem {module} : {gap['statement']} := by
  exact {root}.solve
"""
    data=(src+'\n-- Gate elimination rules adapted from merged L-meta-27460 (Apache-2.0).\n'+tail).encode()
    return data,validate.validate(gap,data)
