"""Research port of LinkN.enc2; clause groups ordered as in upstream Lean.
No Lean kernel receipt is implied by this Python encoding.
"""
import itertools

def wd(n,s): return (1<<n)+n+s+2
def ix(n,s,kd,j,a): return (kd*(s+1)+j)*wd(n,s)+a
def P(v): return 2*v+2
def Q(v): return 2*v+3
def L(v,b): return P(v) if b else Q(v)
def log2(x): return x.bit_length()-1

def rep_rows(n,m):
    return [ (1<<u)|(1<<(n+v)) for u in range(n) for v in range(m) ]
def g_mask(n,m,M):
    def g(r):
        lo=r%(1<<n); hi=r>>n
        return bool((M>>(m*log2(lo)+log2(hi)))&1)
    return g

def enc2(n,s,g,rows):
    F=[]
    def add(c):
        if c: F.append(list(c))
    for j in range(s): add([P(ix(n,s,0,j,d)) for d in range(4)])
    for e in (1,2):
        for j in range(s): add([P(ix(n,s,e,j,k)) for k in range(n+j+1)])
    for e in (1,2):
        for j in range(s):
            for r in rows:
                for k in range(n+j+1):
                    if k<n: add([Q(ix(n,s,e,j,k)), L(ix(n,s,e+3,j,r), bool((r>>k)&1))])
                    elif k<n+j:
                        add([Q(ix(n,s,e,j,k)), Q(ix(n,s,e+3,j,r)), P(ix(n,s,3,k-n,r))])
                        add([Q(ix(n,s,e,j,k)), P(ix(n,s,e+3,j,r)), Q(ix(n,s,3,k-n,r))])
                    else: add([Q(ix(n,s,e,j,k)), Q(ix(n,s,e+3,j,r))])
    for j in range(s):
        for r in rows:
            add([Q(ix(n,s,0,j,0)),Q(ix(n,s,3,j,r)),P(ix(n,s,4,j,r))])
            add([Q(ix(n,s,0,j,0)),Q(ix(n,s,3,j,r)),P(ix(n,s,5,j,r))])
            add([Q(ix(n,s,0,j,0)),P(ix(n,s,3,j,r)),Q(ix(n,s,4,j,r)),Q(ix(n,s,5,j,r))])
            add([Q(ix(n,s,0,j,1)),P(ix(n,s,3,j,r)),Q(ix(n,s,4,j,r))])
            add([Q(ix(n,s,0,j,1)),P(ix(n,s,3,j,r)),Q(ix(n,s,5,j,r))])
            add([Q(ix(n,s,0,j,1)),Q(ix(n,s,3,j,r)),P(ix(n,s,4,j,r)),P(ix(n,s,5,j,r))])
            add([Q(ix(n,s,0,j,2)),P(ix(n,s,3,j,r))])
            add([Q(ix(n,s,0,j,3)),P(ix(n,s,3,j,r)),P(ix(n,s,4,j,r))])
            add([Q(ix(n,s,0,j,3)),Q(ix(n,s,3,j,r)),Q(ix(n,s,4,j,r))])
    add([P(ix(n,s,6,0,k)) for k in range(n+s+1)])
    for r in rows:
        for k in range(n+s+1):
            if k<n:
                if bool((r>>k)&1)!=g(r): add([Q(ix(n,s,6,0,k))])
            elif k<n+s:
                add([Q(ix(n,s,6,0,k)), L(ix(n,s,3,k-n,r), g(r))])
            else:
                if g(r): add([Q(ix(n,s,6,0,k))])
    if s>0: add([P(ix(n,s,6,0,n+s-1)),P(ix(n,s,7,s-1,0))])
    for j in range(s):
        add([Q(ix(n,s,7,j,0)),P(ix(n,s,0,j,2))])
        add([Q(ix(n,s,7,j,0)),P(ix(n,s,1,j,n+j))])
        add([Q(ix(n,s,7,j,0)),P(ix(n,s,2,j,n+j))])
        add([P(ix(n,s,7,j,0)),Q(ix(n,s,0,j,2))])
        add([P(ix(n,s,7,j,0)),Q(ix(n,s,1,j,n+j))])
        add([P(ix(n,s,7,j,0)),Q(ix(n,s,2,j,n+j))])
    if s>=1:
        for j in range(s-1): add([Q(ix(n,s,7,j+1,0)),P(ix(n,s,7,j,0))])
    for j in range(s):
        for i in range(j):
            add([Q(ix(n,s,7,i,0)),Q(ix(n,s,1,j,n+i))])
            add([Q(ix(n,s,7,i,0)),Q(ix(n,s,2,j,n+i))])
    for j in range(s):
        for k in range(n+j+1):
            for l in range(k+1):
                c=[Q(ix(n,s,1,j,k)),Q(ix(n,s,2,j,l)),P(ix(n,s,7,j,0))]
                if l==k: c.append(P(ix(n,s,0,j,3)))
                add(c)
    for j in range(s-1):
        c=[]
        for t in range(s-1-j):
            c.append(P(ix(n,s,1,j+1+t,n+j)))
        for t in range(s-1-j):
            c.append(P(ix(n,s,2,j+1+t,n+j)))
        c.append(P(ix(n,s,7,j,0))); add(c)
    for j in range(s):
        for k in range(n+j+1): add([Q(ix(n,s,0,j,3)),Q(ix(n,s,1,j,k)),P(ix(n,s,2,j,k))])
    for j in range(s):
        for i in range(j): add([Q(ix(n,s,0,j,3)),Q(ix(n,s,0,i,3)),Q(ix(n,s,1,j,n+i))])
    # fLex
    for j in range(s-1):
        base=[P(ix(n,s,7,j,0)),P(ix(n,s,1,j+1,n+j)),P(ix(n,s,2,j+1,n+j))]
        for a in range(n+j+1):
            for b in range(a): add([Q(ix(n,s,1,j,a)),Q(ix(n,s,1,j+1,b))]+base)
            for c in range(n+j+1):
                for d in range(c): add([Q(ix(n,s,1,j,a)),Q(ix(n,s,1,j+1,a)),Q(ix(n,s,2,j,c)),Q(ix(n,s,2,j+1,d))]+base)
                add([Q(ix(n,s,1,j,a)),Q(ix(n,s,1,j+1,a)),Q(ix(n,s,2,j,c)),Q(ix(n,s,2,j+1,c)),Q(ix(n,s,0,j,1))]+base)
                add([Q(ix(n,s,1,j,a)),Q(ix(n,s,1,j+1,a)),Q(ix(n,s,2,j,c)),Q(ix(n,s,2,j+1,c)),Q(ix(n,s,0,j+1,0))]+base)
    return F

