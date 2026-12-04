"""Exact-value to monotone-equivalence transport, source only."""
import sys,re,json,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
INDEX=json.loads((HERE/'index.json').read_text())
BODY=r'Nat\.testBit \((?P<hi>\d{1,10}) \* 2 \^ 32 \+ (?P<lo>\d{1,10})\) \(∑ i : Fin 6, if x i then 2 \^ \(i : ℕ\) else 0\)'
PAT=re.compile(r'∀ s : ℕ, PEqualNP\.MetaComplexity\.HasCircuitSize 6 \(fun x : Fin 6 → Bool => (?P<body>'+BODY+r')\) s → ∃ C : PEqualNP\.CircuitLowerBounds\.Circuit, PEqualNP\.MetaComplexity\.Monotone2 C ∧ C\.size ≤ s ∧ ∀ x : Fin 6 → Bool, C\.eval \(List\.ofFn x\) = (?P=body)')
def parse(statement):
    m=PAT.fullmatch(' '.join(statement.split()))
    if not m:return None
    hi,lo=int(m['hi']),int(m['lo'])
    if hi>=2**32 or lo>=2**32:return None
    t=(hi<<32)+lo
    if not 0<t<2**64-1 or any(t>>x&1 and not(t>>(x|1<<i)&1) for x in range(64) for i in range(6)):return None
    return t

def signature(t):
    return t.bit_count(),tuple(sorted(sum(t>>x&1 for x in range(64) if x>>i&1) for i in range(6)))
def dual(t):
    return ((1<<64)-1)^sum((t>>x&1)<<(63-x) for x in range(64))

SIGNATURES={signature(f['table']) for f in INDEX['facts']}
def matches(statement):
    t=parse(statement)
    return t is not None and (signature(t) in SIGNATURES or signature(dual(t)) in SIGNATURES)

def engines():
    research=HERE.parents[1]/'research'
    for path in (research/'value_exact',research/'restriction_extension'):
        if str(path) not in sys.path:sys.path.insert(0,str(path))
    import census,emit,extend
    return census,emit,extend

def compact_base(mirror,rev,fact,root):
    git=['git','--git-dir='+str(mirror)]
    path=fact['source'];blob=fact['blob']
    if subprocess.check_output(git+['rev-parse',rev+':'+path],text=True,timeout=5).strip()!=blob:raise ValueError('pin mismatch')
    src=subprocess.check_output(git+['cat-file','blob',blob],text=True)
    if re.search(r'[\u0400-\u052f]',src):raise ValueError('unsupported language')
    old='PEqualNP.Outside.'+Path(path).stem
    hits=list(re.finditer(r'(?m)^theorem '+re.escape(old)+r'\s*:',src))
    if len(hits)!=1:raise ValueError('ambiguous theorem')
    m=hits[0];nested=root+'.Base'
    imports=re.findall(r'(?m)^import ([A-Za-z0-9_.]+)$',src)
    prefix=re.sub(r'(?m)^import [A-Za-z0-9_.]+\s*\n','',src[:m.start()])
    scope=re.search(r'(?m)^open [^\n]+ in\s*\Z',prefix)
    scoped=scope[0].strip()+'\n' if scope else ''
    if scope:prefix=prefix[:scope.start()]
    def rename(text):
        text=text.replace(old+'_aux',nested+'.Aux').replace(old,nested)
        short=old.rsplit('.',1)[-1]
        for name,target in ((short+'_aux',nested+'.Aux'),(short,nested)):
            text=re.sub(r'(?<![\w.])'+re.escape(name)+r'(?=\.)',lambda _:target,text)
        return text
    leaf=rename(prefix)+'\nnamespace '+nested+'\n'+rename(scoped)+'lemma exactBase :'+rename(src[m.end():]).rstrip()+'\nend '+nested
    gpath='lean/PEqualNP/Outside/V_meta_9949__k9.lean'
    generic=subprocess.check_output(git+['show',rev+':'+gpath],text=True)
    gblob=subprocess.check_output(git+['rev-parse',rev+':'+gpath],text=True).strip()
    if re.search(r'[\u0400-\u052f]',generic):raise ValueError('unsupported language')
    def cut(a,b):return generic[generic.index(a):generic.index(b)]
    helper='namespace '+root+'\nopen PEqualNP.CircuitLowerBounds PEqualNP.MetaComplexity\nabbrev BFn (n : ℕ) := (Fin n → Bool) → Bool\n'
    helper+=''.join([cut('lemma lMMp ','open PEqualNP.CircuitLowerBounds'),cut('lemma z0 ','lemma z2 '),cut('def wmap ','lemma ks '),cut('def tableFn ','lemma lo18368211356893118184 ')])
    note='-- Adapted from open-goat/pequalnp-proofs (Apache-2.0).\n-- Exact base '+path+' blob '+blob+'.\n-- Relabelling helper '+gpath+' blob '+gblob+'.\n'
    text=''.join('import '+x+'\n' for x in dict.fromkeys(['PEqualNP.Defs']+imports))+'\n'+note+leaf+'\n'+helper
    text=re.sub(r'(?m)^(\s*)(private |protected )?theorem\b',r'\1\2lemma',text)
    return re.sub(r'(?m)^(set_option [A-Za-z.]+ [0-9]+ in) +(?=set_option )',r'\1\n',text)

def build(q,row,mirror,rev):
    from missions.pnp import validate
    census,emit,extend=engines()
    t=parse(q['statement'])
    if t is None or t!=row['table']:raise ValueError('table binding')
    k=row['upper'];ch=row['chain'];g,o=row['witness']
    if row['exact_floor']!=k or len(ch)!=1 or ch[0]['kind']!='source':raise ValueError('not direct source')
    f=ch[0]['fact']
    if f['kind']!='exact' or f['n']!=6 or f['lower']!=k or len(census.active(t,6))!=6 or len(census.active(f['table'],6))!=6:raise ValueError('not exact full-support six-input source')
    if len(g)!=k or any(op not in ('and','or') for op,_ in g) or extend.replay(6,g,o)!=t:raise ValueError('monotone witness mismatch')
    root=q['module']+'_aux'
    base=compact_base(mirror,rev,f,root)
    flip=row.get('dual') is True
    u=dual(t) if flip else t
    pm=emit.general_permutation(u,f['table'],6)
    transition=''
    h='h'
    if flip:
        helper=(HERE.parents[1]/'research'/'value_dual'/'Dual.lean').read_text()
        helper=helper.replace('import PEqualNP.Defs\n','').replace('#print axioms VicheDual.dual_iff','')
        helper=re.sub(r'(?m)^theorem\b','lemma',helper)
        base+='\n'+helper+'\n'
        h='hd'
        transition=f'''  have hd := VicheDual.transfer (f := tableFn {t}) ⟨fun _ => true, by decide⟩ h
  have eqDual : VicheDual.dualFn (tableFn {t}) = tableFn {u} :=
    equalSix (by decide)
  rw [eqDual] at hd
'''
    body=PAT.fullmatch(' '.join(q['statement'].split()))['body']
    gl=', '.join('⟨GateOp.'+op+', ['+', '.join(map(str,args))+']⟩' for op,args in g)
    tail=f"""
def monoTarget : BFn 6 := fun x => {body}
lemma monoTarget_eq : monoTarget = tableFn {t} := equalSix (by decide)

set_option maxRecDepth 100000 in
set_option maxHeartbeats 0 in
lemma monoLower (s : Nat) (h : HasCircuitSize 6 monoTarget s) : {k} ≤ s := by
  rw [monoTarget_eq] at h
{transition}  let r : Fin 6 → Fin 6 := ![{', '.join(map(str,pm))}]
  have eqLeaf : (fun x : Fin 6 → Bool => tableFn {u} (x ∘ r)) =
      (fun x : Fin 6 → Bool => ({f['table']} : ℕ).testBit (tableIndex x)) :=
    equalSix (by decide)
  have mapped := yn r (tableFn {u}) s {h}
  rw [eqLeaf] at mapped
  exact Base.exactBase.2 s mapped

def monoWitness : Circuit := ⟨[{gl}], {o}⟩

set_option maxRecDepth 100000 in
set_option maxHeartbeats 0 in
lemma monoWitness_ok : ∀ x : Fin 6 → Bool, monoWitness.eval (List.ofFn x) = monoTarget x := by
  have eq : (fun x : Fin 6 → Bool => monoWitness.eval (List.ofFn x)) = monoTarget :=
    equalSix (by decide)
  exact congrFun eq

lemma solveMono (s : Nat) (h : HasCircuitSize 6 monoTarget s) :
    ∃ C : Circuit, Monotone2 C ∧ C.size ≤ s ∧
      ∀ x : Fin 6 → Bool, C.eval (List.ofFn x) = monoTarget x := by
  refine ⟨monoWitness, by simp [Monotone2, monoWitness], ?_, monoWitness_ok⟩
  change {k} ≤ s
  exact monoLower s h

end {root}

theorem {q['module']} : {q['statement']} := by
  exact {root}.solveMono
"""
    data=(base+'\n'+tail).encode()
    return data,validate.validate(q,data)

def candidate(q,mirror):
    from missions.pnp import validate
    t=parse(q['statement'])
    if t is None:raise ValueError('unsupported statement')
    census,emit,extend=engines()
    rev=INDEX['revision']; git=['git','--git-dir='+str(mirror)]
    subprocess.run(git+['merge-base','--is-ancestor',rev,'refs/remotes/upstream/main'],check=True,timeout=5)
    for flip in (False,True):
        u=dual(t) if flip else t
        for f in INDEX['facts']:
            if signature(u)!=signature(f['table']):continue
            try:pm=emit.general_permutation(u,f['table'],6)
            except ValueError:continue
            path=f['source'];blob=f['blob'];k=f['lower']
            if subprocess.check_output(git+['rev-parse',rev+':'+path],text=True,timeout=5).strip()!=blob:continue
            src=subprocess.check_output(git+['cat-file','blob',blob],text=True,timeout=5)
            if re.search(r'[\u0400-\u052f]',src):continue
            facts,_=census.extract(src,len(src.encode()),blob,path,Path(path).stem,k)
            if not facts or facts[0]!=f:continue
            inv={j:i for i,j in enumerate(pm)}
            for g,o in extend.extract(src,6,f['table'],k):
                if any(op not in ('and','or') for op,_ in g):continue
                w=[(('or' if op=='and' else 'and') if flip else op,[inv.get(x,x) for x in args]) for op,args in g]
                out=inv.get(o,o)
                if extend.replay(6,w,out)!=t:continue
                try:
                    return build(q,dict(table=t,upper=k,exact_floor=k,chain=[dict(kind='source',fact=f)],witness=(w,out),dual=flip),mirror,rev)
                except (ValueError,validate.InvalidCandidate):
                    continue
    raise ValueError('no independently replayed exact orbit')

def main():
    sys.path.insert(0,str(HERE.parents[4]))
    from missions.pnp import validate
    import argparse,os
    p=argparse.ArgumentParser()
    p.add_argument('gap');p.add_argument('statement');p.add_argument('output')
    a=p.parse_args()
    if not re.fullmatch(r'L-(?:meta|lib)-[0-9]+',a.gap):return 3
    mod='PEqualNP.Outside.'+a.gap.replace('-','_')
    q=dict(id=a.gap,module=mod,file='lean/'+mod.replace('.','/')+'.lean',imports=['PEqualNP.Defs'],statement=Path(a.statement).read_text())
    try:data,_=candidate(q,Path(os.environ.get('PNP_MIRROR','/var/lib/lubko/wd/viche-state/pnp/cache/fork.git')))
    except (ValueError,subprocess.SubprocessError,OSError,validate.InvalidCandidate) as exc:
        print(str(exc),file=sys.stderr);return 3
    Path(a.output).write_bytes(data);return 0

if __name__=='__main__':raise SystemExit(main())
