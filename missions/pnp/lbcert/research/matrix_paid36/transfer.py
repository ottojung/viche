"""Native numerical restriction floors with explicit quantification over supports.
No Lean proof or value binding.
"""
import itertools,json,collections,time,sys
from pathlib import Path
from census import catalogue,supports,subcores
from controls import inputs
def mandatory(t,n,m):
    rows=[(t>>(i*m))&((1<<m)-1) for i in range(n)]
    cols=[sum((t>>(i*m+j)&1)<<i for i in range(n)) for j in range(m)]
    r=[i for i in range(n) if any((rows[i]>>j&1) and cols[j]!=(1<<n)-1 for j in range(m))]
    c=[j for j in range(m) if any((cols[j]>>i&1) and rows[i]!=(1<<m)-1 for i in range(n))]
    return sum(1<<i for i in r)+sum(1<<(n+j) for j in c)
def lower_case(t,core,idx,mono,kind):
    # If a circuit has a NOT, it needs >= |support| total gates. Every
    # erased used input saves at least one gate when restricted (including
    # shared DAGs), by the live constant-wire count argument.
    cs=[(rr,cc,a,mask,core[idx[a]]['lower'],mono[idx[a]]['lower']) for rr,cc,a,mask in subcores(t)]
    ss=supports(t,6,6)
    base=min(s.bit_count() for s in ss)-1
    per=[]
    for s in ss:
        b=s.bit_count() # one or more NOTs
        witness=None
        for rr,cc,a,mask,k,_ in cs:
            floor=k+(s&~mask).bit_count()
            if floor>b:
                b=floor;witness=dict(rows=rr,cols=cc,table=a,canon=idx[a],core_lower=k,deleted=(s&~mask).bit_count())
        per.append(dict(support=s,lower=b,core=witness))
    nonmono=min(p['lower'] for p in per)
    mand=mandatory(t,6,6)
    monotone=mand.bit_count()-1
    mono_witness=None
    for rr,cc,a,mask,_,k in cs:
        floor=k+(mand&~mask).bit_count()
        if floor>monotone:
            monotone=floor;mono_witness=dict(rows=rr,cols=cc,table=a,core_lower=k,deleted=(mand&~mask).bit_count())
    return dict(table=t,kind=kind,structural=base,lower=min(monotone,nonmono),monotone_lower=monotone,not_lower=nonmono,monotone_core=mono_witness,supports=len(ss),worst_supports=[p for p in per if p['lower']==nonmono],hist=dict(collections.Counter(p['lower'] for p in per)))
def verify_support():
    # Independent equality-partition check for every 3x3 target.
    n=m=3;ins=inputs(n,m)
    for t in range(1,511):
        got=set(supports(t,n,m))
        want=set()
        for s in range(1<<6):
            classes={};ok=True
            for p in range(9):
                signature=sum(1<<i for i,w in enumerate(ins) if s>>i&1 and w>>p&1)
                label=t>>p&1
                if signature in classes and classes[signature]!=label:ok=False;break
                classes[signature]=label
            if ok:want.add(s)
        assert got==want,(t,got,want)
    print('support characterization: 510 exhaustive targets passed',flush=True)
def main():
    verify_support()
    _,idx=catalogue()
    mono0=json.load(open('mono-core.json'));mono0=mono0['results'] if isinstance(mono0,dict) else mono0
    mono={r['table']:r for r in mono0}
    allrows=json.load(open('snapshot.json'));out=[]
    for kind,n in [('one',1),('general',15)]:
        p=Path(f'core-{n}.json')
        if not p.exists():continue
        core={r['table']:r for r in json.loads(p.read_text())}
        if len(core)!=190:
            print('partial core',kind,len(core),flush=True)
            continue
        for r in allrows:
            if r['kind']!=kind:continue
            out.append(dict(id=r['id'],offer=r['offer'],pr_open=r['pr_open'],held=r['held'],**lower_case(r['table'],core,idx,mono,kind)))
        focus=6852223361 if kind=='one' else 15985091105
        print('focus',json.dumps(lower_case(focus,core,idx,mono,kind)),flush=True)
        subset=[r for r in out if r['kind']==kind]
        print(kind,len(subset),'lower distribution',collections.Counter(r['lower'] for r in subset),'improved',sum(r['lower']>r['structural'] for r in subset),'offers',sum(r['offer'] is True for r in subset),flush=True)
    Path('transfer-results.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
