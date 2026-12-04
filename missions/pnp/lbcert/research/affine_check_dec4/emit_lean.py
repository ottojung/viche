"""Emit Lean refutation control from independently replayed affine proof."""
import argparse,json
from pathlib import Path
from affine_dpll import Problem,audit
from gauss_cert import certificate,verify

def fs(xs):
    return '{'+', '.join(xs)+'}' if xs else '∅'

def form(mask,b):
    return fs([f'({i//b}, {i%b})' for i in range(mask.bit_length()) if mask>>i&1])

def eq(l,b):
    return f'({form(abs(l),b)}, {"true" if l>0 else "false"})'

def clause(c,b):
    return fs([eq(l,b) for l in sorted(c)])

def ax(c,b):
    assert all(abs(l).bit_count()==1 for l in c)
    return fs([f'(({(abs(l).bit_length()-1)//b}, {(abs(l).bit_length()-1)%b}), {"true" if l>0 else "false"})' for l in sorted(c)])

def emit(q):
    p=Problem(q['p'],q['b']);assert q['b']==2
    proof=q['proof'];audit(p,proof)
    lines=[]
    for i,(c,h) in reversed(list(enumerate(proof))):
        if h is None:step=f'.ax {ax(c,p.b)}'
        elif h[0]=='w':
            a=h[1];rows=certificate(proof[a][0],c,p.n);assert verify(proof[a][0],c,rows,p.n)
            cert='['+', '.join('['+', '.join(eq(l,p.b) for l in row)+']' for row in rows)+']'
            step=f'.wk {i-1-a} {cert}'
        else:
            _,a,b,v=h
            # Upstream expects first premise containing parity=false.
            if v>0:a,b=b,a
            step=f'.rs {i-1-a} {i-1-b} {form(abs(v),p.b)}'
        lines.append(f'  ({clause(c,p.b)}, {step})')
    m=p.p;n=len(proof)
    return f"""import AffineCheck

namespace Viche.AffineControl
open PEqualNP.ProofComplexity
open Viche.AffineCheck

set_option maxRecDepth 100000
set_option maxHeartbeats 0

def cert : List (LinClause (Fin {m} × Fin 2) × Step (Fin {m} × Fin 2)) := [
"""+',\n'.join(lines)+f"""
]

theorem checked : check (axBPHP {m}) cert = true := by decide +kernel

theorem refutation : ∃ π : List (LinClause (Fin {m} × Fin 2)),
    IsLinRefutation (BPHP {m} 2) π ∧ π.length ≤ {n} := by
  refine ⟨cert.map Prod.fst, ⟨check_sound _ _ (axBPHP_sound {m}) _ checked, ?_⟩, ?_⟩
  · exact List.mem_cons_self ..
  · decide +kernel

#print axioms refutation
end Viche.AffineControl
"""

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('input');a.add_argument('output');a=a.parse_args()
    Path(a.output).write_text(emit(json.loads(Path(a.input).read_text())))
