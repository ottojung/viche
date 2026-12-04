"""Emit an uncompiled paid-NOT lower-bound fragment for arbitrary tables.
Adapted from public checked MarkedInversionRank (Apache-2.0), but changing
the input list means a new Lean check is mandatory before any use."""
import hashlib,re,random
from pathlib import Path
from general_core import masks,full
from general_bounds import decreases
HERE=Path(__file__).parent
SOURCE=HERE/'MarkedInversionRank.lean'
def fragment(n,t,namespace='PEqualNP.GeneralInversionResearch'):
    src=SOURCE.read_text()
    assert 'namespace PEqualNP.MarkedInversionRank' in src
    src=src.replace('namespace PEqualNP.MarkedInversionRank','namespace '+namespace).replace('end PEqualNP.MarkedInversionRank','end '+namespace)
    # Adapt to precisely the inputs of HasCircuitSize, not appended constants.
    a=src.index('private theorem input_order')
    b=src.index('private def driverNumber',a)
    src=src[:a]+'''private theorem input_order {n : Nat} {x y : Fin n → Bool}
    (xy : ∀ i, x i = true → y i = true) :
    ordered (List.ofFn x) (List.ofFn y) := by
  refine ⟨by simp, ?_⟩
  intro i hi
  by_cases h : i < n
  · have hx : x ⟨i,h⟩ = true := by
      simpa [List.getD_eq_getElem?_getD,List.getElem?_eq_getElem,h] using hi
    simpa [List.getD_eq_getElem?_getD,List.getElem?_eq_getElem,h] using xy ⟨i,h⟩ hx
  · have hlen : (List.ofFn x).length ≤ i := by simpa using Nat.le_of_not_gt h
    simp [List.getD_eq_getElem?_getD, List.getElem?_eq_none hlen] at hi
'''+src[b:]
    src=src.replace('List.ofFn x ++ [false,true]','List.ofFn x').replace('List.ofFn y ++ [false,true]','List.ofFn y')
    # Use the existing definitions of NotBracket, not a new gate-count convention.
    assert '++ [false,true]' not in src
    src=src.replace('import PEqualNP.Defs.NotBracket\n','')
    src=src.replace('import PEqualNP.Defs.MetaComplexity','import PEqualNP.Defs')
    src=src.replace('private theorem code_len', '''def paidCount (C : Circuit) : Nat := (C.gates.filter mark).length

private theorem code_len''')
    src=src.replace('PEqualNP.NotBracket.notCount C','paidCount C')
    a=src.index('  have size : (C.gates.filter mark).length')
    b=src.index('  refine ⟨h,',a)
    src=src[:a]+'''  have size : (C.gates.filter mark).length = paidCount C := rfl
'''+src[b:]
    d,k,chain=decreases(t,n)
    if not k:raise ValueError('no paid inversion lower bound needed')
    falls=[(a,b) for a,b in zip(chain,chain[1:]) if t>>a&1 and not(t>>b&1)]
    assert len(falls)==d
    tail=f'''
open PEqualNP.CircuitLowerBounds PEqualNP.MetaComplexity

def target (x : Fin {n} → Bool) : Bool := ({t} : Nat).testBit (tableIndex x)
def point (v : Nat) : Fin {n} → Bool := fun i => v.testBit i.val

theorem paid_floor (C : Circuit) (fan : FanInTwo C)
    (he : ∀ x : Fin {n} → Bool, C.eval (List.ofFn x) = target x) :
    {k} ≤ paidCount C := by
  obtain ⟨rank, hm, hr, hs⟩ := circuit_rank (n := {n}) C fan
  have dropRank (x y : Fin {n} → Bool) (hxy : x ≤ y)
      (hx : target x = true) (hy : target y = false) : rank x < rank y := by
    apply lt_of_le_of_ne (hm hxy)
    intro eq
    have ax : (C.wires (List.ofFn x)).getD C.output false = true := by
      exact (he x).trans hx
    have ay := hs x y hxy eq C.output ax
    have byEval : C.eval (List.ofFn y) = true := ay
    rw [he y, hy] at byEval
    contradiction
'''
    for i,(a,b) in enumerate(falls):
        tail+=f'  have fall{i} : rank (point {a}) < rank (point {b}) :=\n    dropRank _ _ (by decide +kernel) (by decide +kernel) (by decide +kernel)\n'
        if i:
            prev=falls[i-1][1]
            tail+=f'  have join{i} : rank (point {prev}) ≤ rank (point {a}) := hm (by decide +kernel)\n'
    tail+=f'''  have big := hr (point {falls[-1][1]})
  by_contra! small
  interval_cases hc : paidCount C <;> simp [hc] at big <;> omega

'''
    return src.replace('end '+namespace,tail+'end '+namespace)

def check_driver(gates,n):
    """Independent finite replay of the rank invariant, including constants and missing wires."""
    fs=full(n);ws=list(masks(n));notw=[]
    for op,args in gates:
        ins=[ws[i] if 0<=i<len(ws) else 0 for i in args]
        if op=='and':
            w=fs
            for x in ins:w&=x
        elif op=='or':
            w=0
            for x in ins:w|=x
        else:
            w=fs^(ins[0] if ins else 0);notw.append(w)
        ws.append(w)
    rank=[sum((1-(w>>x&1))<<(len(notw)-1-i) for i,w in enumerate(notw)) for x in range(1<<n)]
    for x in range(1<<n):
        assert rank[x]<2**len(notw)
        for y in range(1<<n):
            if x&y!=x:continue
            assert rank[x]<=rank[y]
            if rank[x]==rank[y]:
                assert all(not(w>>x&1) or (w>>y&1) for w in ws)
    for w in ws:assert decreases(w,n)[1]<=len(notw)
def test():
    rng=random.Random(20261202)
    for _ in range(1000):
        n=rng.randrange(1,7);g=[]
        for i in range(rng.randrange(1,14)):
            op=rng.choice(('and','or','not'))
            args=[rng.randrange(n+i+2) for _ in range(rng.randrange(3))]
            g.append((op,args))
        check_driver(g,n)
    print('1,000 arbitrary paid-gate circuits: rank, equality monotonicity and inversion-floor checks passed')
if __name__=='__main__':
    test()
    import json
    rows=json.load(open('general-bounds.json'))['rows']
    for r in sorted(rows,key=lambda x:x['upper_hub']-x['contract'])[:3]:
        path=HERE/(r['id']+'-inversion-draft.lean')
        path.write_text(fragment(6,r['table']))
        print(path.name, r['not_floor'],r['decreases'], 'UNCOMPILED')
