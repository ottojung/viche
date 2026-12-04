"""Static exact-value source using public L-meta-29738's paid-gate lemma.
No managed Lean receipt; no lease acquisition or publication."""
import hashlib,json,re,subprocess,sys
from pathlib import Path
from missions.pnp import value,validate
from missions.pnp.lbcert.generators.promise import gen as promise
D=Path(__file__).resolve().parent
PAT=re.compile(r'\(∃ C : PEqualNP\.CircuitLowerBounds\.Circuit, PEqualNP\.MetaComplexity\.FanInTwo C ∧ PEqualNP\.MetaComplexity\.NestedCover\.ReadsBack 10 C ∧ C\.size ≤ @@VALUE@@ ∧ PEqualNP\.Represents\.Represents \(fun \(i : Fin 5\) \(j : Fin 5\) => Nat\.testBit (\d+) \(5 \* i\.val \+ j\.val\)\) C\) ∧ \(∀ C : PEqualNP\.CircuitLowerBounds\.Circuit, PEqualNP\.MetaComplexity\.FanInTwo C → PEqualNP\.MetaComplexity\.NestedCover\.ReadsBack 10 C → PEqualNP\.Represents\.Represents \(fun \(i : Fin 5\) \(j : Fin 5\) => Nat\.testBit \1 \(5 \* i\.val \+ j\.val\)\) C → @@VALUE@@ ≤ C\.size\)')
SHA='ae9f808a4981927ba2eac5a69a737ca049e3273425c446b9ce74d3ebb5e5a37e'
def parse(packet):
    p=value.packet(packet)
    m=PAT.fullmatch(' '.join(p['template'].split()))
    if not m or p['value_holes']!=2 or 'PEqualNP.Defs' not in p['imports']:
        raise ValueError('unsupported exact matrix packet')
    t=int(m[1])
    if not 0<t<(1<<25)-1:raise ValueError('constant/out-of-range matrix')
    return p,t
def emit(packet,record):
    p,t=parse(packet)
    if t!=record['table'] or p['id']!=record['id']:raise ValueError('record identity mismatch')
    k=record['k'];w=record['witness'];proof=record['best']
    if proof is None or proof['status']!='none' or len(w[0])!=k or not 1<=k<=p['value_max']:
        raise ValueError('missing numerical exclusion or invalid witness size')
    if not promise.valid(('matrix',5,5,k,t,'FanInTwo'),w):
        raise ValueError('witness replay')
    for j,(op,args) in enumerate(w[0]):
        if op not in ('and','or','not') or len(args)!=(1 if op=='not' else 2) or any(type(a) is not int or not 0<=a<10+j for a in args):
            raise ValueError('not a readback witness')
    pp=proof['pairs']
    if not pp or any(not 0<=a<25 or not 0<=b<25 or not(t>>a&1) or t>>b&1 for a,b in pp):
        raise ValueError('invalid pair set')
    exact=value.concrete(p,k);mod=exact['module'];aux=mod+'_aux'
    raw=(D/'matrix-template.lean').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA:raise ValueError('template digest')
    gates=', '.join('⟨GateOp.'+op+', ['+', '.join(map(str,args))+']⟩' for op,args in w[0])
    pairs=', '.join(f'({a}, {b})' for a,b in pp)
    opt='set_option maxRecDepth 100000 in\nset_option maxHeartbeats 0 in\n'
    txt='import PEqualNP.Defs\n\nnamespace '+aux+'\n\n'+raw.decode()+f'''
def witness : Circuit := ⟨[{gates}], {w[1]}⟩
def pairs : List (ℕ × ℕ) := [{pairs}]

lemma pairs_ok : ∀ pq ∈ pairs, pq.1 < 25 ∧ pq.2 < 25 ∧
  (BitVec.ofNat 25 {t}).getLsbD pq.1 = true ∧ (BitVec.ofNat 25 {t}).getLsbD pq.2 = false := by decide +kernel

{opt}lemma exclude : ¬ ∃ C : Circuit, FanInTwo C ∧ C.size ≤ {k-1} ∧
    Represents (fun u v : Fin 5 => ({t} : ℕ).testBit (5 * u.val + v.val)) C := by
  apply lb_of_excl {t} {k-1} pairs pairs_ok (by decide)
  have hall : (List.range {k}).all (fun u => (List.range ({k} - u)).all (fun b =>
      (validStarts pairs b u).all (fun W => !search (BitVec.ofNat 25 {t}) pairs b u W))) = true := by
    decide +kernel
  intro b u hbu
  have h1 := List.all_eq_true.mp hall u (List.mem_range.mpr (by omega))
  exact List.all_eq_true.mp h1 b (List.mem_range.mpr (by omega))

lemma fit : FanInTwo witness := by
  intro g hg
  simp only [witness, List.mem_cons, List.not_mem_nil, or_false] at hg
  rcases hg with {' | '.join(['rfl']*k)} <;> simp

lemma reads : PEqualNP.MetaComplexity.NestedCover.ReadsBack 10 witness := by
  unfold PEqualNP.MetaComplexity.NestedCover.ReadsBack PEqualNP.MetaComplexity.NestedCover.gateAt
  decide +kernel

{opt}lemma represents : Represents (fun u v : Fin 5 => ({t} : ℕ).testBit (5 * u.val + v.val)) witness := by decide +kernel

end {aux}

open PEqualNP.CircuitLowerBounds PEqualNP.MetaComplexity PEqualNP.Represents in
theorem {mod} : {exact['statement']} := by
  constructor
  · exact ⟨{aux}.witness, {aux}.fit, {aux}.reads, by decide, {aux}.represents⟩
  · intro C hfit _ hrep
    by_contra hn
    exact {aux}.exclude ⟨C, hfit, by omega, hrep⟩
'''
    data=txt.encode();meta=dict(id=p['id'],file=exact['path'],module=mod,statement=exact['statement'],imports=p['imports'])
    return data,validate.validate(meta,data)
if __name__=='__main__':
    records=json.load(open(sys.argv[1]));packets={r['id']:r['packet'] for r in json.load(open(sys.argv[2]))}
    out=Path(sys.argv[3]);out.mkdir(exist_ok=True)
    result=[]
    for r in records:
        if not r['best']:continue
        data,digest=emit(packets[r['id']],r)
        file=out/('V_'+r['id'][2:].replace('-','_')+'__k'+str(r['k'])+'.lean');file.write_bytes(data)
        result.append(dict(id=r['id'],k=r['k'],bytes=len(data),digest=digest,file=str(file),nodes=r['best']['nodes'],pairs=len(r['best']['pairs'])))
    (out/'results.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
