"""Exact increasing value proof via sampled-pair free-NOT live-set rejection.

The C search is only an untrusted screen; generated Lean repeats the search.
No lease acquisition, kernel execution, or publication.
"""
from pathlib import Path
import hashlib,re,sys
from missions.pnp import validate,value
HERE=Path(__file__).resolve().parent
ONENOT=HERE.parents[1]/'onenot'
sys.path.insert(0,str(ONENOT))
import monosix,onenot
from screen_binary import cached_screen
TEMPLATE=HERE.parents[1]/'generators'/'monosix'/'template.lean'
TEMPLATE_SHA='618cc509b1f7ecd5ca7ce8f30d6b64ffaca623c732b9ac32236e63b23a2a7e26'
N=7

def packet(q):
    return value.packet(dict(id=q['gid'],kind='value',template=q['template'],
        value_holes=q['value_holes'],value_max=q['max'],file_form=q['file_form'],
        imports=q['imports']))

def body(t):
    return f'({t} : ℕ).testBit (PEqualNP.MetaComplexity.tableIndex x)'

def verify(q,w):
    t=q['table'];gs,o=w;M=len(gs)
    p=packet(q)
    fn=f'PEqualNP.MetaComplexity.HasCircuitSize 7 (fun x : Fin 7 → Bool => {body(t)})'
    expected=fn+' @@VALUE@@ ∧ ∀ t : ℕ, '+fn+' t → @@VALUE@@ ≤ t'
    if ' '.join(p['template'].split())!=expected or not 0<t<(1<<128)-1:
        raise ValueError('unsupported exact value template')
    if not 1<=M<=p['value_max'] or o!=N+M-1:
        raise ValueError('not a final-wire literal witness')
    f=[(t>>x)&1 for x in range(128)]
    if any(f[x] and not f[x|1<<i] for x in range(128) for i in range(N)):
        raise ValueError('not monotone increasing')
    wit=[]
    for j,(op,args) in enumerate(gs):
        if op not in ('and','or') or len(args)!=2 or any(type(i)!=int or not 0<=i<N+j for i in args):
            raise ValueError('invalid witness gate')
        wit.append((args[0],args[1],(0,int(op=='or'),int(op=='or'),1)))
    if not all(onenot.evaluate(N,wit,r)==f[r] for r in range(128)):
        raise ValueError('independent replay failed')
    return p,f,wit

def pairs_of(f):
    pairs=onenot.critical_pairs(N,f)[:120]
    rows=[a for a,b in pairs]+[b for a,b in pairs]
    if not pairs or len(set(tuple(r>>i&1 for r in rows) for i in range(N)))!=N:
        raise ValueError('insufficient separating input columns')
    return pairs

def screen(q,w,binary,seconds=4,limit=8000000):
    p,f,wit=verify(q,w);pairs=pairs_of(f)
    return onenot.general_none(N,f,pairs,len(wit)-1,limit,
                               timeout=seconds,binary=binary)

def emit(q,w):
    p,f,wit=verify(q,w);M=len(wit);pairs=pairs_of(f)
    if hashlib.sha256(TEMPLATE.read_bytes()).hexdigest()!=TEMPLATE_SHA:
        raise ValueError('template digest changed')
    monosix.TEMPLATE=str(TEMPLATE)
    exact=value.concrete(p,M);module=exact['module'];root=module+'_aux'
    # The shared emitter's bound is M_argument-2. For an exact value we
    # reject M-1, and replace its conditional-equivalence tail.
    text=monosix.lean(p['id'],exact['statement'],N,body(q['table']),f,pairs,M+1,wit)
    old='PEqualNP.Outside.'+p['id'].replace('-','_')
    head=text.split('\nlemma solve ',1)[0]
    if len(head)==len(text) or 'lemma reject :' not in head:
        raise ValueError('unexpected shared template shape')
    head=head.replace(old,root)
    tail=f"""
lemma upper : HasCircuitSize 7 target {M} := by
  exact ⟨witness, by simp [FanInTwo, witness], by decide, witness_ok⟩

lemma lower (s : ℕ) (hs : HasCircuitSize 7 target s) : {M} ≤ s := by
  obtain ⟨C, fits, size, computes⟩ := hs
  have hb := bound_from_search rows rfl (by decide) reject sample_ok C.gates C.output fits computes
  have hc : binaryCost C.gates ≤ C.gates.length := List.length_filter_le _ _
  change C.gates.length ≤ s at size
  omega

end {root}

theorem {module} : {exact['statement']} := by
  exact ⟨{root}.upper, {root}.lower⟩
"""
    data=(head+tail).encode()
    meta=dict(id=p['id'],module=module,file=exact['path'],
              statement=exact['statement'],imports=p['imports'])
    return data,validate.validate(meta,data)
