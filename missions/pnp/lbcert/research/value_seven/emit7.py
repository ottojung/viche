"""Assemble an exact seven-input restriction certificate, static-only.

Uses the same pinned upstream generic restriction/permutation helper and
leaf proof as value_exact. Does not compile, acquire or publish.
"""
import argparse,hashlib,itertools,json,re,subprocess,sys
from pathlib import Path
from census7 import HERE,TEMPLATE,FULL,audit
from census import active,compress,restrict
from emit import read_base,read_exact_base,rename_exact_namespace,split_scoped_open
from missions.pnp import validate

def bind(q,k):
    gid=q['gid'];t=q['table']
    if not re.fullmatch(r'L-meta-\d+',gid) or type(k) is not int or not 0<=k<=q['max']:
        raise ValueError('invalid value identity/range')
    m=TEMPLATE.fullmatch(' '.join(q['template'].split()))
    path='lean/PEqualNP/Outside/V_'+gid[2:].replace('-','_')+'__k<k>.lean'
    if not m or int(m[1])!=t or int(m[2])!=t or q['file_form']!=path or q['value_holes']!=2:
        raise ValueError('template mismatch')
    file=path.replace('<k>',str(k))
    return dict(id=gid,statement=q['template'].replace('@@VALUE@@',str(k)),
                file=file,module=file[5:-5].replace('/','.'),imports=q['imports'])

def fixed(t,p,b):
    return sum((t>>((x&~(1<<p))|(int(b)<<p))&1)<<x for x in range(128))

def mapping(t,source,n):
    a=active(t,7);b=active(source,n)
    if len(a)!=len(b):raise ValueError('different support')
    for q in itertools.permutations(b):
        p=[0]*7
        for i,j in zip(a,q):p[i]=j
        if all((t>>sum(((x>>j)&1)<<i for i,j in enumerate(p))&1)==(source>>x&1) for x in range(1<<n)):
            return p
    raise ValueError('leaf map unavailable')

def flexible_exact_base(mirror,rev,fact,root):
    """Recognize alternative upstream namespace layouts, preserving proof bodies."""
    git=['git','--git-dir='+str(mirror)]
    path=fact['source'];blob=fact['blob']
    if subprocess.check_output(git+['rev-parse',rev+':'+path],text=True).strip()!=blob:
        raise ValueError('exact source blob mismatch')
    src=subprocess.check_output(git+['cat-file','blob',blob],text=True)
    if re.search(r'[\u0400-\u052f]',src):raise ValueError('unsupported language')
    old='PEqualNP.Outside.'+Path(path).stem
    hit=list(re.finditer(r'(?m)^theorem '+re.escape(old)+r'\s*:',src))
    if len(hit)!=1:raise ValueError('ambiguous exact theorem')
    m=hit[0];nested=root+'.Base'
    imports=re.findall(r'(?m)^import ([A-Za-z0-9_.]+)$',src)
    prefix=re.sub(r'(?m)^import [A-Za-z0-9_.]+\s*\n','',src[:m.start()])
    # Map old_aux to Base.Aux, not an unrelated root Base_aux.
    prefix,scope=split_scoped_open(prefix)
    def rename(text):
        return rename_exact_namespace(text,old,nested)
    prefix=rename(prefix)
    tail=rename(scope)+'lemma exactBase :'+rename(src[m.end():])
    generic_path='lean/PEqualNP/Outside/V_meta_9949__k9.lean'
    generic=subprocess.check_output(git+['show',rev+':'+generic_path],text=True)
    generic_blob=subprocess.check_output(git+['rev-parse',rev+':'+generic_path],text=True).strip()
    if re.search(r'[\u0400-\u052f]',generic):raise ValueError('unsupported language')
    a=generic.index('-- Lower bound adapted from L-meta-5446.')
    b=generic.index('def tableFn ');c=generic.index('lemma lo18368211356893118184 ')
    generic=(generic[:a]+generic[b:c]).replace('PEqualNP.Outside.V_meta_9949__k9',root)
    generic=re.sub(r'(?m)^import [A-Za-z0-9_.]+\s*\n','',generic)
    note='-- Adapted from open-goat/pequalnp-proofs (Apache-2.0).\n-- Exact base '+path+' blob '+blob+'.\n-- Restriction helper '+generic_path+' blob '+generic_blob+'.\n'
    body=''.join('import '+x+'\n' for x in dict.fromkeys(['PEqualNP.Defs']+imports))+'\n'+note+prefix+'\nnamespace '+nested+'\n'+tail.rstrip()+'\nend '+nested+'\n\n'+generic.rstrip()
    body=re.sub(r'(?m)^(\s*)(private |protected )?theorem\b',r'\1\2lemma',body)
    return body

def normalize_options(body):
    # Split chains of scoped options; preserve the order and every literal.
    return re.sub(r'(?m)^(set_option [A-Za-z.]+ [0-9]+ in) +(?=set_option )',r'\1\n',body)

def source(mirror,rev,fact,root):
    if fact['kind']=='exact':return normalize_options(flexible_exact_base(mirror,rev,fact,root))
    old,body=read_base(mirror,rev,fact)
    body=body.replace(old,root)
    body=re.sub(r'(?m)^(\s*)(private |protected )?theorem\b',r'\1\2lemma',body)
    return body.replace('namespace '+root,
        '-- Adapted from open-goat/pequalnp-proofs (Apache-2.0).\n'
        '-- Upstream '+fact['source']+' blob '+fact['blob']+'.\nnamespace '+root,1)

def diagonal(t,i,j):
    """Identify input j with input i and remove coordinate j."""
    if not 0<=i<j<7:raise ValueError('invalid identification pair')
    return sum(((t>>((x&((1<<j)-1))|((x>>j)<<(j+1))|(((x>>i)&1)<<j)))&1)<<x for x in range(64))


def diagonal_mapping(t,i,j,f):
    from emit import general_permutation
    child=diagonal(t,i,j)
    if f['kind']!='exact' or f['n']!=6 or len(active(child,6))!=6 or len(active(f['table'],6))!=6:
        raise ValueError('not full-support exact diagonal leaf')
    pm=general_permutation(child,f['table'],6)
    return [pm[x if x<j else i if x==j else x-1] for x in range(7)]


def diagonal_bound(t,floors,lower,chain):
    """Direct accepted full-support diagonal leaves, only a stronger floor."""
    if len(active(t,7))!=7:return lower,chain
    for i,j in itertools.combinations(range(7),2):
        child=diagonal(t,i,j)
        if len(active(child,6))!=6:continue
        for f in floors.candidates(child,6):
            if f['kind']!='exact' or f['n']!=6 or f['lower']<=lower or len(active(f['table'],6))!=6:continue
            diagonal_mapping(t,i,j,f)
            lower=f['lower']
            chain=[dict(kind='diagonal',i=i,j=j),dict(kind='source',table=child,n=6,fact=f)]
    return lower,chain


def build(mirror,rev,q):
    t,k=q['table'],q['lower']
    if q['upper']!=k or not q['chain'] or q['chain'][-1]['kind']!='source':
        raise ValueError('no source-backed matching bounds')
    meta=bind(q,k);root=meta['module']+'_aux'
    fact=q['chain'][-1]['fact'];base=source(mirror,rev,fact,root)
    cur=t;cur_s='s';cur_h='h';lines=[]
    diagonal_step=q['chain'][0] if len(q['chain'])==2 and q['chain'][0]['kind']=='diagonal' else None
    for j,step in enumerate([] if diagonal_step else q['chain'][:-1],1):
        z,n,a=compress(cur,7)
        if step['kind']!='restriction' or (z,n)!=(step['table'],step['n']):
            raise ValueError('invalid restriction trace')
        p=a[step['i']];b=bool(step['b']);new=fixed(cur,p,b)
        if compress(new,7)[:2]!=compress(step['child'],n-1)[:2]:raise ValueError('child mismatch')
        dep=next(x for x in range(128) if (cur>>x^cur>>(x^(1<<p)))&1)
        nc0=next(x for x in range(128) if not(new>>x&1))
        nc1=next(x for x in range(128) if new>>x&1)
        ss,hh=f's{j}',f'h{j}';bt=str(b).lower()
        lines.extend([
          f'  have eq{j} : fix (tableFn7 {cur}) {p} {bt} = tableFn7 {new} := equalSeven (by decide)',
          f'  obtain ⟨{ss}, sz{j}, {hh}⟩ := q70 6 (tableFn7 {cur}) {p} {bt} {cur_s}',
          f'    ⟨assignment7 {dep}, by decide⟩ ⟨assignment7 {nc0}, assignment7 {nc1}, by decide⟩ {cur_h}',
          f'  change HasCircuitSize 7 (fix (tableFn7 {cur}) {p} {bt}) {ss} at {hh}',
          f'  rw [eq{j}] at {hh}'])
        cur,cur_s,cur_h=new,ss,hh
    n=fact.get('n',6)
    if diagonal_step:
        i,j=diagonal_step['i'],diagonal_step['j']
        child=diagonal(t,i,j)
        if q['chain'][-1]['table']!=child or q['chain'][-1]['n']!=6 or fact['lower']!=k:
            raise ValueError('diagonal leaf or bound mismatch')
        p=diagonal_mapping(t,i,j,fact)
    else:
        if compress(cur,7)[:2]!=(q['chain'][-1]['table'],q['chain'][-1]['n']):raise ValueError('leaf mismatch')
        p=mapping(cur,fact['table'],n)
        if fact['lower']+len(q['chain'])-1!=k:raise ValueError('bound arithmetic')
    leaf=f'(fun x : Fin {n} → Bool => ({fact["table"]} : ℕ).testBit (tableIndex x))'
    proof=f'Base.exactBase.2 {cur_s} mapped' if fact['kind']=='exact' else f'{fact["lemma"]} {cur_s} mapped'
    if fact['kind']=='internal':
        if n!=6:raise ValueError('internal lemma width')
        leaf=f'tableFn {fact["table"]}'
    pm='!['+', '.join(map(str,p))+']'
    gates,out=q['witness']
    if len(gates)!=k or not audit(t,gates,out):raise ValueError('upper witness mismatch')
    gl=',\n    '.join('⟨GateOp.'+op+', ['+', '.join(map(str,args))+']⟩' for op,args in gates)
    eqproof='equalSix (by decide)' if n==6 else 'by decide +kernel'
    tail=f"""
def tableFn7 (a : Nat) (x : Fin 7 → Bool) : Bool := a.testBit (tableIndex x)
def assignment7 (a : Nat) (i : Fin 7) : Bool := a.testBit i.val

lemma vectorSeven (x : Fin 7 → Bool) : x = ![x 0, x 1, x 2, x 3, x 4, x 5, x 6] := by
  funext i
  fin_cases i <;> rfl

lemma equalSeven {{f g : BFn 7}}
    (h : ∀ a b c d e v w : Bool, f ![a,b,c,d,e,v,w] = g ![a,b,c,d,e,v,w]) : f = g := by
  funext x
  rw [vectorSeven x]
  exact h (x 0) (x 1) (x 2) (x 3) (x 4) (x 5) (x 6)

set_option maxRecDepth 100000 in
set_option maxHeartbeats 0 in
lemma targetLower (s : Nat) (h : HasCircuitSize 7 (tableFn7 {t}) s) : {k} ≤ s := by
{chr(10).join(lines)}
  let r : Fin 7 → Fin {n} := {pm}
  have eqLeaf : (fun x : Fin {n} → Bool => tableFn7 {cur} (x ∘ r)) = {leaf} :=
    {eqproof}
  have mapped := yn r (tableFn7 {cur}) {cur_s} {cur_h}
  rw [eqLeaf] at mapped
  have hl := {proof}
  omega

def targetWitness : Circuit := ⟨[{gl}], {out}⟩

set_option maxRecDepth 100000 in
set_option maxHeartbeats 0 in
lemma targetUpper : HasCircuitSize 7 (tableFn7 {t}) {k} := by
  refine ⟨targetWitness, by simp [FanInTwo, targetWitness], by decide, ?_⟩
  have eq : (fun x : Fin 7 → Bool => targetWitness.eval (List.ofFn x)) = tableFn7 {t} :=
    equalSeven (by decide)
  exact congrFun eq

end {root}

theorem {meta['module']} : {meta['statement']} := by
  exact ⟨{root}.targetUpper, {root}.targetLower⟩
"""
    data=(base+'\n'+tail).encode()
    return meta,data,validate.validate(meta,data)

def main():
    p=argparse.ArgumentParser();p.add_argument('mirror');p.add_argument('results',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    d=json.loads(a.results.read_text());out=[]
    for q in d['rows']:
        if 'lower' not in q or q['lower']!=q['upper']:continue
        try:
            m,data,digest=build(a.mirror,d['revision'],q)
            f=a.out/Path(m['file']).name;f.write_bytes(data)
            out.append(dict(gid=q['gid'],k=q['lower'],digest=digest,bytes=len(data),file=str(f)))
            print(q['gid'],'static',q['lower'],len(data),digest[:12],flush=True)
        except (ValueError,validate.InvalidCandidate) as e:print(q['gid'],'refused',str(e)[:240],flush=True)
    (a.out/'results.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
