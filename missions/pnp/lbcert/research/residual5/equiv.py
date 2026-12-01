"""Exact six/seven-input monotone-equivalence certificate from residual bounds."""
import re
from missions.pnp import validate
from missions.pnp.lbcert.research.residual5 import emit,library

HEAD=r'∀ s : ℕ, PEqualNP\.MetaComplexity\.HasCircuitSize {n} \(fun x : Fin {n} → Bool => (?P<body>{body})\) s → ∃ C : PEqualNP\.CircuitLowerBounds\.Circuit, PEqualNP\.MetaComplexity\.Monotone2 C ∧ C\.size ≤ s ∧ ∀ x : Fin {n} → Bool, C\.eval \(List\.ofFn x\) = (?P=body)'
BODY6=r'Nat\.testBit \((?P<hi>\d{1,10}) \* 2 \^ 32 \+ (?P<lo>\d{1,10})\) \(∑ i : Fin 6, if x i then 2 \^ \(i : ℕ\) else 0\)'
BODY7=r'Nat\.testBit (?P<table>\d{1,39}) \(∑ i : Fin 7, if x i then 2 \^ \(i : ℕ\) else 0\)'
PAT={6:re.compile(HEAD.format(n=6,body=BODY6)),7:re.compile(HEAD.format(n=7,body=BODY7))}

def parse(s):
    s=' '.join(s.split())
    for n,pat in PAT.items():
        m=pat.fullmatch(s)
        if not m:continue
        if n==6:
            hi,lo=int(m['hi']),int(m['lo'])
            if hi>=1<<32 or lo>=1<<32:return None
            t=(hi<<32)+lo
        else:t=int(m['table'])
        if library.increasing(t,n):return n,t,m['body']
    return None

def build(gap,w,lib=None):
    m=parse(gap['statement'])
    if m is None or not re.fullmatch(r'L-meta-\d+',gap['id']):
        raise ValueError('unsupported monotone equivalence')
    n,t,body=m;module='PEqualNP.Outside.'+gap['id'].replace('-','_')
    if gap['module']!=module or gap['file']!='lean/'+module.replace('.','/')+'.lean':
        raise ValueError('metadata mismatch')
    lib=lib or library.default();B,f,paid=lib.bound(t,n);M=len(w[0])
    if M>B+1 or any(op not in ('and','or') for op,_ in w[0]):
        raise ValueError('witness exceeds monotone bound')
    root=module+'_aux';src,v,B=emit.common(root,t,n,w,body,lib,need=M-1)
    src+=f"""
lemma solve (s : ℕ) (hs : HasCircuitSize {n} target s) :
    ∃ C : Circuit, Monotone2 C ∧ C.size ≤ s ∧ ∀ x : Fin {n} → Bool, C.eval (List.ofFn x) = target x := by
  obtain ⟨C, fits, size, computes⟩ := hs
  by_cases hn : ∃ g ∈ C.gates, g.op = GateOp.not
  · have hb := bound_of_LB {v} {B} {v}_lb C.gates C.output (fun g hg => fits g hg)
      (fun x => (computes x).trans (targetEq x).symm)
    have hl := binary_lt C.gates hn
    change C.gates.length ≤ s at size
    refine ⟨targetWitness, by simp [Monotone2, targetWitness], ?_, witness_ok⟩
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
    data=src.encode()
    return data,validate.validate(gap,data)
