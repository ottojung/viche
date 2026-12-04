"""Historical coverage measurements; no acquisition, staging or compiler."""
import argparse,collections,json,statistics,sys,time
from pathlib import Path
from missions.pnp.lbcert.research.residual5 import library,emit,equiv

HERE=Path(__file__).resolve().parent
R=HERE.parent
sys.path.insert(0,str(R/'value_factor'))
sys.path.insert(0,str(R/'value_interval'))
import factoring,rewrite,interval

def value_packet(q,n):
    if 'template' in q:
        return dict(id=q['gid'],kind='value',template=q['template'],value_holes=q['value_holes'],
                    value_max=q['max'],file_form=q['file_form'],imports=q['imports'])
    # Historical six-input records lack immutable desk packet metadata.
    # Construct synthetic exact shape only for offline emitter tests.
    t=q['table'];gid=q['gid']
    f=f"PEqualNP.MetaComplexity.HasCircuitSize {n} (fun x : Fin {n} → Bool => ({t} : ℕ).testBit (PEqualNP.MetaComplexity.tableIndex x))"
    return dict(id=gid,kind='value',template=f+' @@VALUE@@ ∧ ∀ t : ℕ, '+f+' t → @@VALUE@@ ≤ t',
                value_holes=2,value_max=100,file_form='lean/PEqualNP/Outside/V_'+gid[2:].replace('-','_')+'__k<k>.lean',
                imports=['PEqualNP.Defs'])

def eq_packet(q,n):
    t=q['table'];gid=q['id'];a=f'({t>>32} * 2 ^ 32 + {t&0xffffffff})' if n==6 else str(t)
    body=f'Nat.testBit {a} (∑ i : Fin {n}, if x i then 2 ^ (i : ℕ) else 0)'
    s=f'∀ s : ℕ, PEqualNP.MetaComplexity.HasCircuitSize {n} (fun x : Fin {n} → Bool => {body}) s → ∃ C : PEqualNP.CircuitLowerBounds.Circuit, PEqualNP.MetaComplexity.Monotone2 C ∧ C.size ≤ s ∧ ∀ x : Fin {n} → Bool, C.eval (List.ofFn x) = {body}'
    module='PEqualNP.Outside.'+gid.replace('-','_')
    return dict(id=gid,module=module,file='lean/'+module.replace('.','/')+'.lean',statement=s,imports=['PEqualNP.Defs'])

def synth(t,n,paid,goal,solver):
    w=(factoring.decreasing if paid else factoring.synthesize)(t,n,seconds=.15,trials=48)
    if w:w=rewrite.rewrite(n,*w,seconds=.1)
    if w and len(w[0])<=goal:return w
    f=t^(((1<<(1<<n))-1) if paid else 0)
    other=solver.witness(n,f,seconds=.45)
    if other:
        if paid:
            g,o=other;other=(g+[('not',[o])],n+len(g))
        other=rewrite.rewrite(n,*other,seconds=.1)
        if w is None or len(other[0])<len(w[0]):w=other
    return w

def rows(cohort):
    if cohort=='value6':
        return [q for q in json.load(open(R/'value_exact/results-1735.json'))['rows']
                if q.get('upper') is not None and q['upper']>q['lower']]
    if cohort=='value7':
        return json.load(open(R/'value_seven/increasing-benchmark.json'))['rows'] + [
          q for q in json.load(open(R/'value_seven/benchmark.json'))['numerical_rows'] if q.get('polarity')==[1]*7]
    if cohort=='equiv7':
        return json.load(open(R/'functional_decomp/equivalence-input.json'))['rows']
    raise ValueError('unknown cohort')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cohort',choices=['value6','value7','equiv7'])
    p.add_argument('output',type=Path)
    p.add_argument('--source-dir',type=Path)
    a=p.parse_args()
    n=int(a.cohort[-1]);isvalue=a.cohort.startswith('value')
    lib=library.default();solver=interval.Solver(width=2,interpolation=False,max_splits=5)
    out=[];start=time.monotonic()
    if a.source_dir:a.source_dir.mkdir(exist_ok=True,parents=True)
    for q in rows(a.cohort):
        t=q['table'];gid=q.get('gid',q.get('id'));paid=library.polarity(t,n)
        if paid is None:continue
        B,f,paid=lib.bound(t,n);old=library.b.lower(f)[0]
        w=q.get('witness')
        goal=B+paid if isvalue else B+1
        if w is None:w=synth(t,n,paid,goal,solver)
        if not w or not factoring.replay(t,n,*w):continue
        k=len(w[0]);r=dict(gid=gid,n=n,old=old+paid,new=B+paid,k=k)
        if B+paid>k:raise ValueError(('inconsistent lower',r))
        r['old_match']=k==old+paid if isvalue else k<=old+1
        r['new_match']=k==goal if isvalue else k<=goal
        if r['new_match'] and not r['old_match']:
            if isvalue:
                m,raw,digest=emit.build_value(value_packet(q,n),n,w,lib)
            else:
                m=eq_packet(q,n);raw,digest=equiv.build(m,w,lib)
            r.update(static=True,digest=digest,bytes=len(raw),witness=w)
            if a.source_dir:(a.source_dir/Path(m['file']).name).write_bytes(raw)
        out.append(r)
        if len(out)%20==0 or r.get('static'):
            print(len(out),'raised',sum(x['old']<x['new'] for x in out),'new static',sum(x.get('static',False) for x in out),flush=True)
            a.output.write_text(json.dumps(out,indent=2)+'\n')
    a.output.write_text(json.dumps(out,indent=2)+'\n')
    print(a.cohort,len(out),'raised',sum(x['old']<x['new'] for x in out),'old matches',sum(x['old_match'] for x in out),'new matches',sum(x['new_match'] for x in out),'new static',sum(x.get('static',False) for x in out),'seconds',time.monotonic()-start,flush=True)
if __name__=='__main__':main()
