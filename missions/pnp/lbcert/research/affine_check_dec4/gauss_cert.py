"""GF(2) weakening certificates for the Lean AffineWeak checker."""
import argparse,itertools,json,random,time
from pathlib import Path
from affine_dpll import Problem,Proof,solve,audit

def vec(l,n):
    # A false equation with positive sign has RHS zero; negative has RHS one.
    return abs(l)|((l<0)<<n)

def combine(ls,n):
    z=0
    for l in ls:z^=vec(l,n)
    return z

def certificate(C,D,n):
    """Rows of D whose XOR equals each row of C, or the contradiction 0=1.
    Original input clauses contain only nonzero forms; the internal certificate
    may produce a zero-form result. No assumption of consistency of D.
    """
    D=sorted(set(D));basis={}
    for i,l in enumerate(D):
        z=vec(l,n);w=1<<i
        while z:
            k=z.bit_length()-1
            if k not in basis:basis[k]=(z,w);break
            a,b=basis[k];z^=a;w^=b
    def witness(z):
        w=0
        while z:
            k=z.bit_length()-1
            if k not in basis:return None
            a,b=basis[k];z^=a;w^=b
        return [l for i,l in enumerate(D) if w>>i&1]
    contra=witness(1<<n)
    if contra is not None:return [contra]
    out=[]
    for l in sorted(set(C)):
        w=witness(vec(l,n))
        if w is None:return None
        out.append(w)
    return out

def verify(C,D,rows,n):
    if rows is None:return False
    if any(not set(r)<=set(D) for r in rows):return False
    z={combine(r,n) for r in rows}
    return (1<<n) in z or all(vec(l,n) in z for l in C)

def semantic(C,D,n):
    def sat(ls,a):
        return any(bool((abs(l)&a).bit_count()&1)==(l>0) for l in ls)
    return all(not sat(C,a) or sat(D,a) for a in range(1<<n))

def tests():
    rng=random.Random(20261204);cnt=0;yes=0
    # Include empty clauses, duplicate dependent forms, and inconsistent
    # falsifying systems. Exhaust all 2^n assignments as independent oracle.
    for n in range(1,7):
        forms=[s*l for l in range(1,1<<n) for s in (-1,1)]
        for _ in range(1000):
            C=rng.sample(forms,rng.randrange(min(8,len(forms))+1))
            D=rng.sample(forms,rng.randrange(min(9,len(forms))+1))
            w=certificate(C,D,n);good=semantic(C,D,n)
            assert (w is not None)==good,(n,C,D,w)
            assert verify(C,D,w,n)==good
            cnt+=1;yes+=good
    print('Gaussian controls',cnt,'valid weakenings',yes,flush=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--test',action='store_true');ap.add_argument('--proof');ap.add_argument('--out',default='affine-witness.json');a=ap.parse_args()
    if a.test:tests();return
    # Independently generate a genuinely parity-using control. No competitive
    # claim; search and certificate generation remain separate.
    p=Problem(5,2)
    if a.proof:
        q=json.load(open(a.proof))['proof'];audit(p,q)
    else:
        best=None
        for i in range(25):
            pr=Proof(p);j=solve(pr,p.full,(),random.Random(20261204+i),2+i%2,[4000]);q=pr.export(j);audit(p,q)
            if any(h is not None and h[0]=='w' for _,h in q) and any(abs(l).bit_count()>1 for c,h in q for l in c):
                if best is None or len(q)<len(best):best=q
        assert best is not None
        q=best
    rows=[]
    for i,(c,h) in enumerate(q):
        if h and h[0]=='w':
            D=q[i][0];C=q[h[1]][0];w=certificate(C,D,p.n)
            assert w is not None and verify(C,D,w,p.n) and semantic(C,D,p.n)
            rows.append(dict(line=i,source=h[1],rows=w))
    print('proof length',len(q),'affine weakenings',len(rows),'total XOR rows',sum(len(r['rows']) for r in rows),flush=True)
    Path(a.out).write_text(json.dumps(dict(p=p.p,b=p.b,proof=q,length=len(q),weakenings=rows),indent=2)+'\n')

if __name__=='__main__':main()
