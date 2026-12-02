"""Offline exact-value source assembly. A static validator is not Lean.
No claim, lease, binding, posting, or unbound compilation is performed."""
import json,sys,re,hashlib
from pathlib import Path
from paid_sat import replay
from general_bounds import decreases
from emit_binary import emit
from inversion import fragment
sys.path.insert(0,str(Path(__file__).resolve().parents[5]))
from missions.pnp import validate,value

def build(row,witness,lib,extra):
    gid=row['id'];t=witness['table'];g=witness['gates'];n=6;k=len(g)
    assert replay(n,g)==t
    p=value.packet(row)
    from missions.pnp.value_research import table_of
    assert table_of(p,n)==t
    con=value.concrete(p,k)
    mod=con['module'];root=mod+'_aux'
    binary,info=emit(t,n,lib,root+'.Binary',extra)
    inv=fragment(n,t,root+'.Inversion')
    not_floor=decreases(t,n)[1];B=info['bound']
    assert B+not_floor==k,(B,not_floor,k)
    inv=re.sub(r'(?m)^(\s*)(private |protected )?theorem\b',r'\1\2lemma',inv)
    inv=re.sub(r'(?m)^import [^\n]+\n','',inv)
    inv=inv.replace('end '+root+'.Inversion',f'''
lemma count_partition (gs : List Gate) :
    {root}.Binary.bc gs + (gs.filter mark).length = gs.length := by
  induction gs with
  | nil => rfl
  | cons g gs ih =>
    cases h : g.op <;> simp [{root}.Binary.bc,{root}.Binary.isBinary,mark,h] at ih ⊢ <;> omega

lemma gate_partition (C : Circuit) :
    {root}.Binary.bc C.gates + paidCount C = C.gates.length := by
  exact count_partition C.gates

end {root}.Inversion
''')
    gs=', '.join('⟨GateOp.'+op+', ['+str(a)+('' if op=='not' else ', '+str(b))+']⟩' for op,a,b in g)
    proof=binary+'\n'+inv+f'''
namespace {root}

open PEqualNP.CircuitLowerBounds PEqualNP.MetaComplexity

def target (x : Fin 6 → Bool) : Bool := ({t} : Nat).testBit (tableIndex x)
def targetWitness : Circuit := ⟨[{gs}], {n+k-1}⟩

set_option maxRecDepth 100000 in
set_option maxHeartbeats 0 in
lemma upper : HasCircuitSize 6 target {k} := by
  refine ⟨targetWitness, by simp [FanInTwo,targetWitness], by decide, ?_⟩
  decide +kernel

lemma lower (s : Nat) (h : HasCircuitSize 6 target s) : {k} ≤ s := by
  obtain ⟨C, fits, size, computes⟩ := h
  have hb := Binary.binary_floor C fits computes
  have hn := Inversion.paid_floor C fits computes
  have hp := Inversion.gate_partition C
  change C.gates.length ≤ s at size
  omega

end {root}

theorem {mod} : {con['statement']} := by
  exact ⟨{root}.upper, {root}.lower⟩
'''
    info.update(id=gid,table=t,paid=not_floor,k=k,witness=g)
    meta=dict(id=gid,module=mod,file=con['path'],statement=con['statement'],imports=p['imports'])
    return proof,info,meta

if __name__=='__main__':
    rows=json.load(open('value-snapshot.json'))['rows']
    gid='L-meta-129766'
    row=next(x for x in rows if x['id']==gid)
    w=next(r for r in json.load(open('paid-sat.json')) if r['id']==gid and r['status']=='witness')
    proof,info,meta=build(row,w,json.load(open('binary-live.json')),json.load(open('targeted.json')))
    raw=proof.encode()
    print('bound',info['bound'],'paid',info['paid'],'total',info['k'],'nodes',info['nodes'],'bases',len(info['bases']),'bytes',len(raw))
    try:info['static_sha256']=validate.validate(meta,raw)
    except validate.InvalidCandidate as e:info['static_refusal']=str(e)
    print('static',info.get('static_sha256',info.get('static_refusal')))
    Path('L-meta-129766-exact-draft.lean').write_bytes(raw)
    Path('exact-draft-metadata.json').write_text(json.dumps(info,indent=2)+'\n')
