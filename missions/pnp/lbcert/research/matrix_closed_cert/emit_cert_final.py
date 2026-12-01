"""Research-only exact-source emitter for a closed finite-state certificate.
No claim of Lean elaboration or managed receipt.
"""
import hashlib,json,struct,sys,subprocess,re
from pathlib import Path
from missions.pnp import value,validate
from missions.pnp.lbcert.generators.promise import gen as promise
D=Path(__file__).resolve().parent
PAT=re.compile(r'\(∃ C : PEqualNP\.CircuitLowerBounds\.Circuit, PEqualNP\.MetaComplexity\.FanInTwo C ∧ PEqualNP\.MetaComplexity\.NestedCover\.ReadsBack 10 C ∧ C\.size ≤ @@VALUE@@ ∧ PEqualNP\.Represents\.Represents \(fun \(i : Fin 5\) \(j : Fin 5\) => Nat\.testBit (\d+) \(5 \* i\.val \+ j\.val\)\) C\) ∧ \(∀ C : PEqualNP\.CircuitLowerBounds\.Circuit, PEqualNP\.MetaComplexity\.FanInTwo C → PEqualNP\.MetaComplexity\.NestedCover\.ReadsBack 10 C → PEqualNP\.Represents\.Represents \(fun \(i : Fin 5\) \(j : Fin 5\) => Nat\.testBit \1 \(5 \* i\.val \+ j\.val\)\) C → @@VALUE@@ ≤ C\.size\)')
def unpack(raw):
    magic,t,k,dn,gn=struct.unpack_from('<4sIHHH',raw)
    if magic!=b'PC01' or not 1<=dn<=4096:raise ValueError('invalid header')
    d=list(struct.unpack_from('<'+'I'*dn,raw,14));i=14+4*dn;groups=[]
    for _ in range(gn):
        b,u,n,size,length=struct.unpack_from('<BBBII',raw,i);i+=11
        if not 1<=size or not 1<=length<=len(raw)-i:raise ValueError('invalid group')
        data=raw[i:i+length];i+=length
        groups.append((b,u,n,size,data))
    if i!=len(raw):raise ValueError('invalid length')
    return t,k,d,groups
def chunks(data):
    return ', '.join(f'({len(q)}, 0x{int.from_bytes(q,"little"):x})' for i in range(0,len(data),128) for q in [data[i:i+128]])
def proof_template():
    f=D/'matrix-prefix-list.lean';raw=f.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PREFIX_SHA:raise ValueError('prefix digest mismatch')
    return raw.decode()
PREFIX_SHA='c83580fdba0f3e310fcf375d96381b4f859f941899c7d35b2dc6dacbdc775fee'
BRIDGE_SHA='79e5e716e45b5ef9779b479edb9ff6fe1a739b426855502bc9e927b11b3440ff'
def emit(packet,w,certificate,verifier):
    p=value.packet(packet)
    m=PAT.fullmatch(' '.join(p['template'].split()))
    if not m or p['value_holes']!=2 or 'PEqualNP.Defs' not in p['imports']:raise ValueError('unsupported packet')
    t=int(m[1]);k=len(w[0])
    if not 0<t<(1<<25)-1 or not 1<=k<=p['value_max']:raise ValueError('target or bound')
    if not promise.valid(('matrix',5,5,k,t,'FanInTwo'),w):raise ValueError('witness replay')
    for i,(op,args) in enumerate(w[0]):
        if op not in ('and','or','not') or len(args)!=(1 if op=='not' else 2) or any(type(a) is not int or not 0<=a<10+i for a in args):
            raise ValueError('not readback')
    raw=Path(certificate).read_bytes()
    tt,kk,d,groups=unpack(raw)
    if (tt,kk)!=(t,k-1):raise ValueError('certificate target or bound')
    # The independent local verifier never invokes a proof solver or compiler.
    q=subprocess.run([str(Path(verifier).resolve()),str(t),str(k-1),str(Path(certificate).resolve())],capture_output=True,text=True,check=True,timeout=30)
    if not q.stdout.startswith('verified states='):raise ValueError('invalid checker output')
    prefix=proof_template()
    br=(D/'cert-bridge-final.lean').read_bytes()
    if hashlib.sha256(br).hexdigest()!=BRIDGE_SHA:raise ValueError('bridge digest mismatch')
    # Lean source uses literal dictionary and delta chunks. The checker
    # proves closure of what it actually decodes, not what Python says.
    ds='['+', '.join(map(str,d))+']'
    gs='\n'.join(f'def cg{i} : CertGroup := makeGroup {b} {u} {n} [{chunks(data)}]' for i,(b,u,n,size,data) in enumerate(groups))
    names=', '.join('cg'+str(i) for i in range(len(groups)))
    checks='\n'.join('set_option maxRecDepth 1000000 in\nset_option maxHeartbeats 0 in\nlemma cg'+str(i)+'_ok : certGroupOK target pairs db cg'+str(i)+' = true := by decide +kernel\n' for i in range(len(groups)))
    lemmas=', '.join('cg'+str(i)+'_ok' for i in range(len(groups)))
    pp=[(i,j) for i in range(25) if t>>i&1 for j in range(25) if not t>>j&1]
    pairstr=', '.join(f'({a}, {b})' for a,b in pp)
    gates=', '.join('⟨GateOp.'+op+', ['+', '.join(map(str,args))+']⟩' for op,args in w[0])
    ex=value.concrete(p,k);mod=ex['module'];aux=mod+'_aux'
    opt='set_option maxRecDepth 1000000 in\nset_option maxHeartbeats 0 in\n'
    text='import PEqualNP.Defs\n\nnamespace '+aux+'\n'+prefix+'\n'+br.decode()+f'''
def dictionary : List ℕ := {ds}
{gs}
def db : CertDB := makeDB dictionary [{names}]
def pairs : List (ℕ × ℕ) := [{pairstr}]
def target : TT := BitVec.ofNat 25 {t}

lemma pairs_ok : ∀ pq ∈ pairs, pq.1 < 25 ∧ pq.2 < 25 ∧
    target.getLsbD pq.1 = true ∧ target.getLsbD pq.2 = false := by decide +kernel

{checks}
{opt}lemma cert_ok : (certEntries db).all (certEntryOK target pairs db) = true := by
  apply certEntries_of_groups
  change ([{names}] : List CertGroup).all (certGroupOK target pairs db) = true
  simp only [List.all_cons, List.all_nil, {lemmas}, Bool.true_and, Bool.and_self]

{opt}lemma roots_ok : certRoots target pairs db {k-1} = true := by
  decide +kernel

lemma lower : ¬ ∃ C : Circuit, FanInTwo C ∧ C.size ≤ {k-1} ∧
    Represents (fun u v : Fin 5 => ({t} : ℕ).testBit (5 * u.val + v.val)) C := by
  exact lb_cert {t} {k-1} pairs db (by decide) pairs_ok cert_ok roots_ok

def witness : Circuit := ⟨[{gates}], {w[1]}⟩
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
theorem {mod} : {ex['statement']} := by
  constructor
  · exact ⟨{aux}.witness, {aux}.fit, {aux}.reads, by decide, {aux}.represents⟩
  · intro C hfit _ hrep
    by_contra hn
    exact {aux}.lower ⟨C, hfit, by omega, hrep⟩
'''
    data=text.encode()
    meta=dict(id=p['id'],file=ex['path'],module=mod,statement=ex['statement'],imports=p['imports'])
    digest=validate.validate(meta,data)
    return data,dict(id=p['id'],value=k,bytes=len(data),sha256=digest,certificate_sha256=hashlib.sha256(raw).hexdigest(),verify=q.stdout.strip())
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    ap.add_argument('--verifier',type=Path,required=True)
    a=ap.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    records=json.loads((D/'fixtures.json').read_text())
    result=[]
    for r in records:
        raw=bytes.fromhex(r['certificate_hex'])
        cert=a.out/(r['id']+'.bin');cert.write_bytes(raw)
        source,meta=emit(r['packet'],r['witness'],cert,a.verifier)
        name='V_'+r['id'][2:].replace('-','_')+'__k'+str(meta['value'])+'.lean'
        (a.out/name).write_bytes(source)
        result.append(dict(meta,file=name))
    (a.out/'manifest.json').write_text(json.dumps(result,indent=2)+'\n')
