"""Exact finite search: exactly two simple-root arms, one double-root arm.
Common translation normalizes min exponent of first two arms to zero.
Third arm may have negative exponents in these translated coordinates.
Zero coefficients allowed in the first two arms, to include binomials."""
from fractions import Fraction as F
from pathlib import Path
from itertools import combinations,product
from collections import defaultdict,Counter
import math,subprocess,sys,json
from double_root import cube,jets

def coeffs(t,T):
    # Euler moments 0=0, 1=1, 2=T; Vandermonde inverse.
    return [F(T-(t[(i+1)%3]+t[(i+2)%3]),(t[i]-t[(i+1)%3])*(t[i]-t[(i+2)%3])) for i in range(3)]
def polynomial_cube(t,a):
    out=defaultdict(F)
    for i,j,k in product(range(3),repeat=3):
        out[t[i]+t[j]+t[k]]+=a[i]*a[j]*a[k]
    return dict(out)
def jetdiff(x,y,T):
    # Work with factorial-divided Euler moments, so ordinary convolution.
    def series(t):
        S=sum(t);E=sum(a*b for a,b in combinations(t,2));C=math.prod(t)
        a=[F(0),F(1),T]
        for i in range(3,13):a.append(S*a[-1]-E*a[-2]+C*a[-3])
        return [v/math.factorial(i) for i,v in enumerate(a)]
    a,b=series(x),series(y)
    # Cube difference, using A-B which starts at t^4.
    assert a[:4]==b[:4] and a[4]!=b[4]
    d=[u-v for u,v in zip(a,b)]
    q=[sum(a[i]*a[n-i]+a[i]*b[n-i]+b[i]*b[n-i] for i in range(n+1)) for n in range(2,11)]
    z=[sum(d[i]*q[n-i-2] for i in range(4,n-1)) for n in range(6,15)]
    assert z[0]
    return tuple(math.factorial(i)*v/z[0] for i,v in enumerate(z)),z[0]

def lowjets(x,y,T):
    def moment(t):
        S=sum(t);E=sum(a*b for a,b in combinations(t,2));C=math.prod(t)
        a=[F(0),F(1),T]
        for i in range(3,8):a.append(S*a[-1]-E*a[-2]+C*a[-3])
        return a
    a,b=moment(x),moment(y)
    assert a[:4]==b[:4] and a[4]!=b[4]
    d=[u-v for u,v in zip(a,b)]
    J1=T+d[5]/(5*d[4])
    J2=d[6]/(15*d[4])+2*T*d[5]/(5*d[4])+F(2,3)*a[3]+T*T/2
    J3=d[7]/(35*d[4])+T*d[6]/(5*d[4])+F(2,5)*(a[3]+3*T*T/4)*d[5]/d[4]+(a[4]+b[4])/4+T*a[3]
    return (F(1),J1,J2,J3)

def main():
    D=int(sys.argv[1]);ct=Counter();out=[]
    # Index by normalized first three derivatives, which uniquely determine the
    # third exponent triple (m,v,w); compute more moments only when needed.
    # Only translate the third support into [-D,D], with width<=D.
    def get_third(m,j2,j3):
        v=2*(j2-m*m);w=F(10,3)*(j3-m**3-F(3,2)*m*v)
        # Uncentered exponent polynomial via e2,e3.
        E=F(m*m,3)-v;C=F(m**3,27)-F(m,3)*v+w
        if E.denominator!=1 or C.denominator!=1:return None
        rt=[i for i in range(-D,D+1) if i**3-m*i*i+E*i-C==0]
        if len(rt)!=3 or max(rt)-min(rt)>D:return None
        return tuple(rt)
    proc=subprocess.Popen(['./mixed_filter',str(D)],stdout=subprocess.PIPE,text=True)
    for l in proc.stdout:
        a=list(map(int,l.split()));x,y=tuple(a[:3]),tuple(a[3:6]);T=F(a[6],a[7]);m=a[8]
        ct['first_moment_candidates']+=1
        low=lowjets(x,y,T)
        assert low[1]==m,(x,y,T,low[1],m)
        if ct["first_moment_candidates"]<=500:
            assert jetdiff(x,y,T)[0][:4]==low
        z=get_third(m,low[2],low[3])
        if z is None:continue
        if max(x+y+z)-min(x+y+z)>D:continue
        ct['third_support_candidates']+=1
        js,lead=jetdiff(x,y,T)
        assert js[:4]==low
        jj=jets(cube(*z))
        norm=tuple(F(jj[i+6],jj[6]*math.comb(i+6,6)) for i in range(9))
        if js!=norm:continue
        ct['jet_matches']+=1
        # Independent exact polynomial replay, including all higher moments.
        p=polynomial_cube(x,coeffs(x,T));q=polynomial_cube(y,coeffs(y,T))
        r=cube(*z);scale=-lead*math.factorial(6)/jj[6]
        acc=defaultdict(F)
        for k,v in p.items():acc[k]+=v
        for k,v in q.items():acc[k]-=v
        for k,v in r.items():acc[k]+=v*scale
        acc={k:v for k,v in acc.items() if v}
        if not acc:ct['identity']+=1;continue
        order=0
        while not sum(v*k**order for k,v in acc.items()):order+=1
        assert order>=15,(x,y,z,order)
        out.append(dict(x=x,y=y,z=z,T=str(T),scale=str(scale),order=order))
        print('COUNTEREXAMPLE',out[-1],flush=True)
    assert proc.wait()==0
    print('screen',D,ct,'witnesses',len(out),flush=True)
    Path('mixed-'+str(D)+'.json').write_text(json.dumps(dict(D=D,counts=ct,witnesses=out),indent=2)+'\n')
if __name__=='__main__':main()
