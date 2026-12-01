"""Exact-value proof candidates via existing public live-set reflection.
Untrusted bounded C screening only; emitted Lean must recheck the entire
finite exclusion. No acquisition, checker invocation or publication here.
"""
import hashlib,re,sys,time,subprocess
from pathlib import Path
from missions.pnp import validate, value, value_research
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'research/value_seven'))
sys.path.insert(0,str(ROOT/'onenot'))
sys.path.insert(0,str(ROOT/'research/value_factor'))
from factoring import replay
from missions.pnp.lbcert.research.value_exact.census import active
from screen_binary import cached_screen

def polarity(t,n):
    if n not in (6,7) or not 0<t<(1<<(1<<n))-1 or len(active(t,n))!=n:
        return None
    if all(not(t>>x&1) or t>>(x|1<<i)&1 for x in range(1<<n) for i in range(n)):
        return 0
    if all(not(t>>(x|1<<i)&1) or t>>x&1 for x in range(1<<n) for i in range(n)):
        return 1
    return None

def bind(q,k,n):
    p=value.packet(dict(id=q['gid'],kind='value',template=q['template'],
                        value_holes=q['value_holes'],value_max=q['max'],
                        file_form=q['file_form'],imports=q['imports']))
    if value_research.table_of(p,n)!=q['table'] or 'PEqualNP.Defs' not in p['imports']:
        raise ValueError('unsupported exact packet')
    b=value.concrete(p,k)
    return dict(id=p['id'],statement=b['statement'],file=b['path'],
                module=b['module'],imports=p['imports'])

def critical(t,n=7):
    a=[]
    for x in range(1<<n):
        for i in range(n):
            if x>>i&1:continue
            y=x|1<<i
            if (t>>x&1)!=(t>>y&1):
                a.append((x,y) if t>>x&1 else (y,x))
    return a

def words(pairs,n=7):
    return [sum(((x>>i)&1)<<j for j,x in enumerate([a for a,b in pairs]+[b for a,b in pairs])) for i in range(n)]

def screen(t,k,pairs,seconds=2,limit=20000,n=7):
    if n not in (6,7) or not 0<seconds<=30 or not 1<=limit<=5000000 or not 0<=k<=11 or not 0<t<(1<<(1<<n))-1 or not 1<=len(pairs)<=120 or any(type(a)!=int or type(b)!=int or not 0<=a<(1<<n) or not 0<=b<(1<<n) or not(t>>a&1) or t>>b&1 for a,b in pairs):
        raise ValueError('bad sample')
    w=words(pairs,n)
    if len(set(w))!=n:return {'status':'duplicate'}
    start=time.monotonic()
    c=cached_screen(Path(__file__).with_name('live_tree.c'),budget=min(seconds,.6))
    if c is None:return {'status':'compiler'}
    inp=f'{n} {len(pairs)} {k} {limit}\n'+'\n'.join(f'{x:x}' for x in w)+'\n'
    st=time.monotonic()
    left=seconds-(st-start)
    if left<=0:return {'status':'timeout'}
    try:
        r=subprocess.run([c],input=inp,text=True,capture_output=True,timeout=left)
        m=re.search(r'states=(\d+)',r.stderr)
        status=r.stdout.strip()
        count=int(m[1]) if m else None
        if r.returncode or status not in ('none','found','limit') or count is None or (status=='none' and count>limit):
            status='error'
        return dict(status=status,states=count,seconds=time.monotonic()-start)
    except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-start)

def build(q,pairs,n=7):
    t=q['table'];k=q['upper'];paid=polarity(t,n)
    if paid is None:raise ValueError('unsupported polarity')
    K=k-paid-1
    if not 0<=K<=11 or len(q['witness'][0])!=k or not replay(t,n,*q['witness']):raise ValueError('bad witness')
    if not 1<=len(pairs)<=120 or any(type(a)!=int or type(b)!=int or not 0<=a<(1<<n) or not 0<=b<(1<<n) or not(t>>a&1) or t>>b&1 for a,b in pairs):
        raise ValueError('bad pairs')
    w=words(pairs,n)
    if len(set(w))!=n:raise ValueError('duplicate sample columns')
    P=len(pairs);W=2*P;meta=bind(q,k,n);ns=meta['module']+'_aux'
    tp=ROOT/'generators/monosix/template.lean'
    raw=tp.read_bytes()
    if hashlib.sha256(raw).hexdigest()!='618cc509b1f7ecd5ca7ce8f30d6b64ffaca623c732b9ac32236e63b23a2a7e26':raise ValueError('template changed')
    s=raw.decode()
    prefix=s.split('\ndef target ',1)[0].replace('PEqualNP.Outside.L_meta_13175',ns)
    prefix=re.sub(r'\b(?:64|32)\b',lambda m:str(W if m[0]=='64' else P),prefix)
    bridge=s[s.index('theorem bound_from_search '):s.index('\ndef rows :')]
    bridge=bridge.replace('Fin 6',f'Fin {n}').replace('inputs.length = 6',f'inputs.length = {n}')
    bridge=bridge.replace('search 6','search '+str(K)).replace('    6 < binaryCost','    '+str(K)+' < binaryCost').replace('search_complete ht 6','search_complete ht '+str(K))
    bridge=re.sub(r'\b64\b',str(W),bridge)
    g,o=q['witness'];gl=', '.join('⟨GateOp.'+op+', ['+', '.join(map(str,args))+']⟩' for op,args in g)
    mono=''
    if paid:
        h=(ROOT/'research/nonmono6/helpers.lean').read_bytes()
        if hashlib.sha256(h).hexdigest()!='1966e6ec9b1db014714409df2614e9c11e5e8e603a7cfd59699b8fcf2328c28e':raise ValueError('monotonicity helper changed')
        mono=h.decode().split('\nlemma impossible ',1)[0].replace('namespace PEqualNP.Outside._AUX_','namespace Mono',1)+'\nend Mono\n'
    lower=f"""lemma lower (s : ℕ) (h : HasCircuitSize {n} target s) : {k} ≤ s := by
  obtain ⟨C, fits, size, computes⟩ := h
  have hb := bound_from_search rows rfl (by decide) reject sample_ok C.gates C.output
    (fun g hg => fits g hg) computes
  change C.gates.length ≤ s at size
"""
    if paid:
        lower+="""  have hn : ∃ g ∈ C.gates, g.op = GateOp.not := by
    by_contra hnot
    have hm : Monotone2 C := by
      intro g hg
      obtain ⟨hop, hcap⟩ := fits g hg
      rcases hop with ha | ho | hn
      · exact ⟨Or.inl ha, hcap⟩
      · exact ⟨Or.inr ho, hcap⟩
      · exact (hnot ⟨g, hg, hn⟩).elim
    have hmono := Mono.eval_mono C hm (fun _ => false) (fun _ => true) (by simp)
    have h0 : target (fun _ => false) = true := by decide
    have h1 : target (fun _ => true) = false := by decide
    rw [computes, computes, h0, h1] at hmono
    exact Bool.false_ne_true (hmono rfl)
  have hc : binaryCost C.gates < C.gates.length := by
    obtain ⟨g, mem, op⟩ := hn
    exact (List.length_filter_lt_length_iff_exists (p := isBinary)).mpr
      ⟨g, mem, by simp [isBinary, op]⟩
"""
    else:
        lower+='  have hc : binaryCost C.gates ≤ C.gates.length := by\n    unfold binaryCost\n    exact List.length_filter_le _ _\n'
    lower+='  omega\n'
    # Prefix opens CircuitLowerBounds in the relevant section; be explicit.
    tail=f"""
open PEqualNP.CircuitLowerBounds PEqualNP.MetaComplexity
{mono}
def target (x : Fin {n} → Bool) : Bool := ({t} : ℕ).testBit (tableIndex x)
{bridge}
-- Paired sample rows (positive, negative); all proof obligations rechecked.
def rows : List W := [{', '.join(hex(x) for x in w)}]
set_option maxRecDepth 1000000 in
set_option maxHeartbeats 0 in
lemma reject : search {K} rows = false := by decide +kernel
set_option maxRecDepth 1000000 in
set_option maxHeartbeats 0 in
lemma sample_ok : ∀ j : Fin {W}, target (fun i => (rows.getD i.val 0)[j.val]) = (~~~goal)[j.val] := by decide +kernel
def targetWitness : Circuit := ⟨[{gl}], {o}⟩
set_option maxRecDepth 1000000 in
set_option maxHeartbeats 0 in
lemma upper : HasCircuitSize {n} target {k} := by
  refine ⟨targetWitness, by simp [FanInTwo, targetWitness], by decide, ?_⟩
  decide +kernel
{lower}
end {ns}
theorem {meta['module']} : {meta['statement']} := by
  exact ⟨{ns}.upper, {ns}.lower⟩
"""
    text=re.sub(r'(?m)^(\s*)(private |protected )?theorem\b',r'\1\2lemma','-- Adapted from the pinned Apache-2.0 proof L-meta-13175; exact finite search is to be checked by Lean.\n'+prefix+'\n'+tail)
    text=text.replace('lemma '+meta['module']+' :','theorem '+meta['module']+' :')
    raw=text.encode()
    return meta,raw,validate.validate(meta,raw)

def candidate(q,seconds=2,n=7):
    """Try a fixed, bounded kernel-shaped search, then emit only on exclusion.

    The result is candidate source. The ordinary Lean check remains mandatory
    before a proof receipt; the screen neither acquires nor submits anything.
    """
    t=q['table'];k=q['upper'];paid=polarity(t,n)
    if paid is None:return {'status':'unsupported'},None
    K=k-paid-1
    if not 0<=K<=10 or not replay(t,n,*q['witness']) or len(q['witness'][0])!=k:
        return {'status':'unsupported'},None
    # More critical pairs prune the exhaustive search more effectively. A
    # deterministic prefix caps bit-vector width; distinct columns required.
    pairs=critical(t,n)[:120]
    if not pairs:return {'status':'unsupported'},None
    r=screen(t,K,pairs,seconds=min(seconds,2),limit=20000,n=n)
    if r['status']!='none':return r,None
    try:
        return r,build(q,pairs,n)
    except (ValueError,validate.InvalidCandidate) as exc:
        return dict(r,status='unsupported',reason=str(exc)[:200]),None

def six_candidate(p,t,seconds=2):
    """Bounded constructive six-input route; no checked corpus dependency."""
    import factoring
    import rewrite
    paid=polarity(t,6)
    if paid is None or seconds<=0:return None
    start=time.monotonic()
    w=(factoring.decreasing if paid else factoring.synthesize)(
        t,6,seconds=min(.15,seconds/4),trials=48)
    if w is None:return None
    w=rewrite.rewrite(6,*w,seconds=min(.1,seconds/4))
    k=len(w[0])
    if k>p['value_max']:return None
    q=dict(gid=p['id'],table=t,max=p['value_max'],imports=p['imports'],
           template=p['template'],file_form=p['file_form'],
           value_holes=p['value_holes'],upper=k,witness=w)
    left=seconds-(time.monotonic()-start)
    if left<=0:return None
    screen,source=candidate(q,seconds=left,n=6)
    if source is None:return None
    return dict(upper=k,screen=screen),*source
