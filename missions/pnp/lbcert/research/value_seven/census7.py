"""Read-only seven-input exact-value leads. No leases or proof claims."""
import argparse,collections,hashlib,json,re,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'value_exact'))
from census import accepted,Floors,restrict,active,compress
sys.path.insert(0,str(HERE.parents[1]/'onenot'))
import monotone_witness

N=7
FULL=(1<<(1<<N))-1
PATTERN=r"PEqualNP\.MetaComplexity\.HasCircuitSize 7 \(fun x : Fin 7 → Bool => \((\d+) : ℕ\)\.testBit \(PEqualNP\.MetaComplexity\.tableIndex x\)\)"
TEMPLATE=re.compile(PATTERN+r" @@VALUE@@ ∧ ∀ t : ℕ, "+PATTERN+r" t → @@VALUE@@ ≤ t")

def offered(doc):
    out=[]
    for q in doc['gaps']:
        if q.get('offerable_now') is not True or q.get('kind')!='value' or q.get('pr_open')!=0:continue
        m=TEMPLATE.fullmatch(' '.join(q.get('template','').split()))
        if not m or m[1]!=m[2] or int(m[1])>FULL:continue
        out.append(dict(gid=q['id'],table=int(m[1]),max=q['value_max'],imports=q.get('imports',[]),
                        template=q['template'],file_form=q['file_form'],value_holes=q['value_holes']))
    return out

def low(f,t):
    z,n,_=compress(t,N)
    if n<N:return f.lower(z,n)
    best=(len(active(t,N))-1,[])
    for i in active(t,N):
        for b in (False,True):
            child=restrict(t,i,b,N)
            if child in (0,(1<<64)-1):continue
            k,chain=f.lower(child,6)
            if k+1>best[0]:
                best=(k+1,[dict(kind='restriction',table=t,n=7,i=i,b=b,child=child)]+chain)
    return best

def unate(t):
    polarity=[]
    for i in range(N):
        a=restrict(t,i,0,N);b=restrict(t,i,1,N)
        if a&~b and b&~a:return None
        polarity.append(int(bool(a&~b)))
    return polarity

def audit(t,gates,out):
    for x in range(128):
        w=[bool(x>>i&1) for i in range(7)]
        for op,args in gates:
            if any(not 0<=a<len(w) for a in args):return False
            if op=='and' and len(args)==2:w.append(w[args[0]] and w[args[1]])
            elif op=='or' and len(args)==2:w.append(w[args[0]] or w[args[1]])
            elif op=='not' and len(args)==1:w.append(not w[args[0]])
            else:return False
        if not 0<=out<len(w) or w[out]!=bool(t>>x&1):return False
    return True

def upper(t,seconds):
    # For decreasing functions complementing the output costs one gate;
    # for mixed unate functions, pay for each negative input instead.
    best=None
    for negout in (False,True):
        f=t^(FULL if negout else 0)
        p=unate(f)
        if p is None:continue
        z=sum(a<<i for i,a in enumerate(p))
        ff=[f>>(x^z)&1 for x in range(128)]
        if sum(p)>4:continue
        w=monotone_witness.synthesize(7,ff,width=3,budget=seconds,decompose=True)
        if w is None:continue
        g=[];a=list(range(7))
        for i,v in enumerate(p):
            if v:a[i]=7+len(g);g.append(('not',[i]))
        for i,j,tt in w:
            a.append(7+len(g));g.append(('or' if tt[1] else 'and',[a[i],a[j]]))
        out=a[-1]
        if negout:g.append(('not',[out]));out=7+len(g)-1
        if not audit(t,g,out):raise ValueError('independent row replay failed')
        if best is None or len(g)<len(best[0]):best=(g,out)
    return best

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mirror');p.add_argument('catalog',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--seconds',type=float,default=.6)
    a=p.parse_args();c=json.loads(a.catalog.read_text())
    r=offered(c)
    rev,num,facts,skips=accepted(a.mirror,'refs/remotes/upstream/main')
    f=Floors(facts);print('corpus',rev,num,len(facts),'offerable',len(r),flush=True)
    for i,q in enumerate(r):
        k,chain=low(f,q['table']);w=upper(q['table'],a.seconds)
        q.update(lower=k,chain=chain,upper=len(w[0]) if w else None,witness=w,
                 polarity=unate(q['table']))
        if w and len(w[0])<k:raise ValueError(('inconsistent bounds',q))
        if i%10==0:print('progress',i+1,'equal',sum(x.get('lower')==x.get('upper') and 'lower' in x for x in r),'upper',sum(x.get('upper') is not None for x in r),flush=True)
        a.output.write_text(json.dumps(dict(revision=rev,source_files=num,facts=len(facts),skipped=skips,catalog_at=c.get('updated_at'),rows=r),indent=2)+'\n')
    print('delta',collections.Counter(q['upper']-q['lower'] if q['upper'] is not None else None for q in r),flush=True)
    print('equal',[(q['gid'],q['lower']) for q in r if q['upper']==q['lower']],flush=True)
if __name__=='__main__':main()
