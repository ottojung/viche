"""Static-only projected exact matrix candidate source. Never compiles or posts."""
import json,re,hashlib,sys
from pathlib import Path
from missions.pnp import value,validate
from missions.pnp.lbcert.generators.promise import gen as promise
from restrict import replay
D=Path(__file__).resolve().parent
PAT=re.compile(r'\(∃ C : PEqualNP\.CircuitLowerBounds\.Circuit, PEqualNP\.MetaComplexity\.Monotone2 C ∧ PEqualNP\.MetaComplexity\.NestedCover\.ReadsBack 12 C ∧ C\.size ≤ @@VALUE@@ ∧ PEqualNP\.Represents\.Represents \(fun \(i : Fin 6\) \(j : Fin 6\) => Nat\.testBit (\d+) \(6 \* i\.val \+ j\.val\)\) C\) ∧ \(∀ C : PEqualNP\.CircuitLowerBounds\.Circuit, PEqualNP\.MetaComplexity\.Monotone2 C → PEqualNP\.MetaComplexity\.NestedCover\.ReadsBack 12 C → PEqualNP\.Represents\.Represents \(fun \(i : Fin 6\) \(j : Fin 6\) => Nat\.testBit \1 \(6 \* i\.val \+ j\.val\)\) C → @@VALUE@@ ≤ C\.size\)')
FULL=(1<<36)-1
INS=[sum(1<<(6*i+j) for i in range(6) for j in range(6) if (i==x if x<6 else j==x-6)) for x in range(12)]
HASHES={'matrix36.lean': 'b7a2845babb4e7affd1e2ed9a5251261fbdbfd519a43e8288cdd5e6dfe2aafb2', 'projection-bridge-filled.lean': 'ccd8927e71e37def28fbfa4f9f7cc891eb35f3d37528c8f4e6dacaa01908ee72', 'projected-exclusion.lean': '72cc548d88cdca16142d688487cd79768939e11a7a37eb50d0a4462c02846745'}
def get(name):
 raw=(D/name).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=HASHES[name]:raise ValueError('template digest')
 return raw.decode()
def evidence(t,b):
 rr=b['rows'];cc=b['cols'];cells=[i*6+j for i in rr for j in cc];mask=sum(1<<x for x in cells);anchor=cells[0]
 def project(w):return (w&mask)|((FULL^mask) if w>>anchor&1 else 0)
 g=project(t);assert 0<g<FULL
 assert sum((t>>x&1)<<i for i,x in enumerate(cells))==b['core']
 pins=sorted({project(w) for w in INS if 0<project(w)<FULL})
 assert len(pins)==8
 forced=[]
 for i,w in enumerate(INS):
  if (i<6 and i in rr) or (i>=6 and i-6 in cc):continue
  assert project(w)==0
  pos=[q for q in range(36) if (t>>q&1) and (w>>q&1)]
  neg=[q for q in range(36) if not t>>q&1]
  for x in pos:
   y=next((y for y in neg if [z for z in INS if (z>>x&1) and not(z>>y&1)]==[w]),None)
   if y is not None:forced.append((w,x,y));break
 assert len(forced)==b['saved']
 pairs=[(cells[i],cells[j]) for i,j in b['pairs']]
 assert all((g>>i&1) and not(g>>j&1) for i,j in pairs)
 # Ensure the filled projection is an injective homomorphic embedding
 # of the 16 selected cells. Every selected input table is reconstructed.
 def embed(v):
  a=sum((v>>i&1)<<q for i,q in enumerate(cells))
  return a|((FULL^mask) if v&1 else 0)
 assert all(project(w)==embed(sum((w>>q&1)<<i for i,q in enumerate(cells))) for w in INS+[t])
 return mask,anchor,pins,forced,pairs
def emit(packet,r):
 p=value.packet(packet);m=PAT.fullmatch(' '.join(p['template'].split()))
 if not m or p['value_holes']!=2 or 'PEqualNP.Defs' not in p['imports']:raise ValueError('unsupported packet')
 t=int(m[1]);k=r['k'];w=r['witness'];b=r['best']
 if t!=r['table'] or p['id']!=r['id'] or b is None or b['status']!='none' or b['core_lower']+b['saved']!=k:raise ValueError('record')
 if len(w[0])!=k or not 1<=k<=p['value_max'] or replay(6,6,w)!=t or not promise.valid(('matrix',6,6,k,t,'Monotone2'),w):raise ValueError('witness')
 mask,anchor,pins,forced,pairs=evidence(t,b);d=b['saved'];kb=b['core_lower']-1
 ex=value.concrete(p,k);mod=ex['module'];aux=mod+'_aux'
 gl=', '.join('⟨GateOp.'+op+', ['+', '.join(map(str,args))+']⟩' for op,args in w[0])
 pins_s=', '.join(f'{v}#36' for v in pins);forced_s=', '.join(f'({v}#36,{i},{j})' for v,i,j in forced);pairs_s=', '.join(f'({i},{j})' for i,j in pairs)
 # Separate each gate budget, allowing a managed checker to localize
 # failures rather than put the entire exclusion in one reduction.
 opt='set_option maxRecDepth 100000 in\nset_option maxHeartbeats 0 in\n'
 checks='\n'.join(opt+f'lemma check{q} : (pins.sublists).all (fun W => !search (project keep target) pairs {q} 0 W) = true := by decide +kernel' for q in range(kb+1))
 cases='\n  '.join(f'· exact check{q}' for q in range(kb+1))
 raw='import PEqualNP.Defs\n\nnamespace '+aux+'\n'+get('matrix36.lean')+f'\ndef projectionAnchor : ℕ := {anchor}\n'+get('projection-bridge-filled.lean')+'\n'+get('projected-exclusion.lean')+f'''
def target : TT := {t}#36
def keep : TT := {mask}#36
def pins : List TT := [{pins_s}]
def forced : List (TT × ℕ × ℕ) := [{forced_s}]
def pairs : List (ℕ × ℕ) := [{pairs_s}]

{opt}lemma forced_ok : ∀ e ∈ forced, e.2.1 < 36 ∧ e.2.2 < 36 ∧
    target.getLsbD e.2.1 = true ∧ target.getLsbD e.2.2 = false ∧
    projectProper keep e.1 = false ∧
    ∀ w ∈ inTTs, w.getLsbD e.2.1 = true → w.getLsbD e.2.2 = false → w = e.1 := by decide +kernel

lemma pins_ok : ∀ w ∈ inTTs, projectProper keep w = true → project keep w ∈ pins := by decide +kernel
lemma pairs_ok : ∀ pq ∈ pairs, pq.1 < 36 ∧ pq.2 < 36 ∧
    (project keep target).getLsbD pq.1 = true ∧ (project keep target).getLsbD pq.2 = false := by decide +kernel

{checks}
lemma excl : ∀ b ≤ {kb}, (pins.sublists).all (fun W => !search (project keep target) pairs b 0 W) = true := by
  intro b hb
  interval_cases b
  {cases}

lemma lower : ¬ ∃ C : Circuit, Monotone2 C ∧ C.size ≤ {k-1} ∧
    Represents (fun u v : Fin 6 => ({t} : ℕ).testBit (6*u.val+v.val)) C := by
  exact projected_lb {t} {k-1} {d} keep pins forced pairs (by decide) (by decide) (by decide)
    forced_ok (by decide) pins_ok (by decide) pairs_ok excl

def witness : Circuit := ⟨[{gl}], {w[1]}⟩
lemma fit : Monotone2 witness := by
  intro g hg
  simp only [witness, List.mem_cons, List.not_mem_nil, or_false] at hg
  rcases hg with {' | '.join(['rfl']*k)} <;> simp
lemma reads : PEqualNP.MetaComplexity.NestedCover.ReadsBack 12 witness := by
  unfold PEqualNP.MetaComplexity.NestedCover.ReadsBack PEqualNP.MetaComplexity.NestedCover.gateAt
  decide +kernel
lemma represents : Represents (fun u v : Fin 6 => ({t} : ℕ).testBit (6*u.val+v.val)) witness := by decide +kernel

end {aux}

open PEqualNP.CircuitLowerBounds PEqualNP.MetaComplexity PEqualNP.Represents in
theorem {mod} : {ex['statement']} := by
  constructor
  · exact ⟨{aux}.witness, {aux}.fit, {aux}.reads, by decide, {aux}.represents⟩
  · intro C hfit _ hrep
    by_contra hn
    exact {aux}.lower ⟨C, hfit, by omega, hrep⟩
'''
 data=raw.encode();meta=dict(id=p['id'],file=ex['path'],module=mod,statement=ex['statement'],imports=p['imports'])
 digest=validate.validate(meta,data)
 return data,dict(id=p['id'],k=k,bytes=len(data),sha256=digest,nodes=b['nodes'],core=b['core'],saved=d,pairs=len(pairs))

if __name__=='__main__':
 packets={x['id']:x['packet'] for x in json.load(open('snapshot.json'))}
 out=Path('projected-sources');out.mkdir(exist_ok=True);results=[]
 for r in json.load(open('core-plans.json')):
  if r['best'] is None:continue
  raw,m=emit(packets[r['id']],r)
  f=out/('V_'+r['id'][2:].replace('-','_')+'__k'+str(r['k'])+'.lean');f.write_bytes(raw)
  f.with_suffix('.json').write_text(json.dumps(packets[r['id']],ensure_ascii=False,indent=2)+'\n')
  results.append(dict(m,file=f.name));print(results[-1],flush=True)
 (out/'manifest.json').write_text(json.dumps(results,indent=2)+'\n')
