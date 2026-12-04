"""Exact bounded screen of three cubed trinomials each vanishing twice.
Scale x by the positive root, so it is 1. Coefficients are fixed up to
real scalar. The normalized Euler derivatives 6..14 must be collinear.
A modular exclusion is rigorous for the enumerated exponent triples,
provided all normalizing denominators are units. Candidates replay exactly."""
import itertools,collections,math,json,sys,subprocess
from fractions import Fraction
from pathlib import Path
P=1000000007
def cube(a,b,c):
    w=(c-b,a-c,b-a);out=collections.Counter()
    for i,j,k in itertools.product(range(3),repeat=3):
        out[(a,b,c)[i]+(a,b,c)[j]+(a,b,c)[k]]+=w[i]*w[j]*w[k]
    return {n:v for n,v in out.items() if v}
def jets(poly):
    return [sum(v*n**k for n,v in poly.items()) for k in range(15)]
def normjet(t):
    a=jets(cube(*t));assert a[:6]==[0]*6 and a[6]!=0
    assert a[6]%P!=0
    return [v*pow(a[6],-1,P)%P for v in a[7:]]
def exact(ts):
    pol=[cube(*t) for t in ts];js=[jets(p) for p in pol]
    x=[[Fraction(v,a[6]) for v in a[6:]] for a in js]
    d=[a-b for a,b in zip(x[1],x[0])];e=[a-b for a,b in zip(x[2],x[0])]
    if not any(d):
        w=[1,-1,0]
    else:
        i=next(i for i,q in enumerate(d) if q)
        if any(a*e[i]!=b*d[i] for a,b in zip(d,e)):return 'mod-only',None
        w=[e[i]-d[i],-e[i],d[i]]
    acc=collections.defaultdict(Fraction)
    for a,q,j in zip(w,pol,js):
        for n,v in q.items():acc[n]+=Fraction(a)*v/j[6]
    acc={n:v for n,v in acc.items() if v}
    if not acc:return 'identity',None
    k=0
    while sum(v*n**k for n,v in acc.items())==0:k+=1
    assert k>=15
    return 'counterexample',dict(supports=ts,weights=list(map(str,w)),order=k,poly={n:str(v) for n,v in acc.items()})
def main():
    D=int(sys.argv[1]);ts=list(itertools.combinations(range(D+1),3))
    path=Path('double-input.txt')
    with path.open('w') as f:
        print(len(ts),file=f)
        for t in ts:print(*t,*normjet(t),file=f)
    p=subprocess.run(['./double_lines'],stdin=path.open(),capture_output=True,text=True,check=True)
    out=[];counts=collections.Counter()
    for l in p.stdout.splitlines():
        if l.startswith('match '):
            ids=list(map(int,l.split()[1:]));s=[ts[i] for i in ids]
            status,w=exact(s);counts[status]+=1
            if w:out.append(w)
        else:print(l)
    print('exact',dict(counts),'witnesses',out,flush=True)
    Path('double-'+str(D)+'.json').write_text(json.dumps(dict(degree=D,triples=len(ts),counts=counts,witnesses=out,screen=p.stderr),indent=2)+'\n')
if __name__=='__main__':main()
