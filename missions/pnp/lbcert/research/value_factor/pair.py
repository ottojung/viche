"""Shared truth-table DAG synthesis for two positive outputs (research-only)."""
import re
from itertools import product
from .factoring import synthesize,replay
from missions.pnp import validate

def variants(n,t):
    a=synthesize(t,n,seconds=.08,trials=32,all_variants=True)
    if a is not None:return a
    a=synthesize(((1<<(1<<n))-1)^t,n,seconds=.08,trials=32,all_variants=True)
    return [(g+[('not',[o])],n+len(g)) for g,o in (a or [])]

def merge(n,a,b):
    full=(1<<(1<<n))-1
    vals=[sum(1<<r for r in range(1<<n) if r>>i&1) for i in range(n)]
    seen={x:i for i,x in enumerate(vals)};gates=[];outs=[]
    for gs,o in (a,b):
        m=list(range(n))
        for op,args in gs:
            u=[m[i] for i in args];x=vals[u[0]]
            if op=='and':x &= vals[u[1]]
            elif op=='or':x |= vals[u[1]]
            elif op=='not':x ^= full
            else:raise ValueError('unknown gate')
            if x not in seen:
                seen[x]=len(vals);vals.append(x);gates.append((op,u))
            m.append(seen[x])
        outs.append(m[o])
    return gates,outs

def joint(n,t,u,k):
    if not 2<=n<=7 or not 0<=k<=64:return None
    best=min((merge(n,a,b) for a,b in product(variants(n,t),variants(n,u))),
             key=lambda w:len(w[0]),default=None)
    if best is None:return None
    g,(i,j)=best
    if not replay(t,n,g,i) or not replay(u,n,g,j):raise ValueError('joint replay failed')
    return best if len(g)<=k else None

def statement(n,t,u,k):
    return (f'∃ C : PEqualNP.CircuitLowerBounds.Circuit, PEqualNP.MetaComplexity.FanInTwo C ∧ C.size ≤ {k} ∧ '
            f'(∀ (k : ℕ) (g : PEqualNP.CircuitLowerBounds.Gate), C.gates[k]? = some g → ∀ a ∈ g.inputs, a < {n} + k) ∧ '
            f'∃ i j : ℕ, i < {n} + C.size ∧ j < {n} + C.size ∧ '
            f'(∀ x : Fin {n} → Bool, (C.wires (List.ofFn x)).getD i false = ({t} : ℕ).testBit (PEqualNP.MetaComplexity.tableIndex x)) ∧ '
            f'(∀ x : Fin {n} → Bool, (C.wires (List.ofFn x)).getD j false = ({u} : ℕ).testBit (PEqualNP.MetaComplexity.tableIndex x))')

def parse(s):
    flat=' '.join(s.split())
    m=re.search(r'C.size ≤ (\d+)',flat);a=re.findall(r'∀ x : Fin (\d+) → Bool, .*?= \((\d+) : ℕ\).testBit',flat)
    if not m or len(a)!=2:return None
    k=int(m[1]);(n,t),(n2,u)=[tuple(map(int,x)) for x in a]
    if not 2<=n<=7 or n!=n2 or not 0<=k<=64:return None
    if not all(0<v<(1<<(1<<n))-1 for v in (t,u)):return None
    return (n,t,u,k) if flat==statement(n,t,u,k) else None

def emit(meta,sol):
    p=parse(meta['statement'])
    if p is None or 'PEqualNP.Defs' not in meta.get('imports',[]):raise ValueError('unsupported positive target')
    n,t,u,k=p;g,(i,j)=sol
    if len(g)>k or not replay(t,n,g,i) or not replay(u,n,g,j):raise ValueError('joint witness mismatch')
    mod=meta['module'];root=mod+'_aux'
    gl=', '.join('⟨GateOp.'+op+', ['+', '.join(map(str,args))+']⟩' for op,args in g)
    data=f"""import PEqualNP.Defs
namespace {root}
open PEqualNP.CircuitLowerBounds PEqualNP.MetaComplexity

def witness : Circuit := ⟨[{gl}], {i}⟩

lemma reads : ∀ (k : ℕ) (g : Gate), witness.gates[k]? = some g → ∀ a ∈ g.inputs, a < {n} + k := by
  intro k g hg
  have hk := (List.getElem?_eq_some_iff.mp hg).1
  change k < {len(g)} at hk
  interval_cases k <;> simp [witness] at hg <;> subst g <;> simp

end {root}

set_option maxRecDepth 100000 in
set_option maxHeartbeats 0 in
theorem {mod} : {meta['statement']} := by
  refine ⟨{root}.witness, by simp [PEqualNP.MetaComplexity.FanInTwo, {root}.witness], by decide,
    {root}.reads, {i}, {j}, by decide, by decide, ?_, ?_⟩
  · decide +kernel
  · decide +kernel
""".encode()
    return data,validate.validate(meta,data)
