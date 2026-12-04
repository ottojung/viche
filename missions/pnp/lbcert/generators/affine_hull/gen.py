"""Exact finite modular affine hull certificates, not proof receipts.
Parse only the literal desk family. The linear algebra is untrusted;
emitted Lean independently verifies each concrete finite obligation.
"""
import itertools,re,sys
from functools import lru_cache
from pathlib import Path
HERE=Path(__file__).resolve().parent

# Whitespace-normalized literal proposition; all three occurrences of width
# and the modulus are bound; refuse any semantic alteration.
def norm(s):return ' '.join(s.split())

def parse(s):
    q=norm(s)
    neg=q.startswith('¬ (')
    if neg:
        if not q.endswith(')'):return None
        q=q[3:-1].strip()
    # Some public files include parentheses, but current desk rows do not.
    if q.startswith('(') and q.endswith(')'):q=q[1:-1].strip()
    N=r'\(Fin @W@ → Bool\)'
    PRE=(r'let bit : \(k : Nat\) → Bool → ZMod k := fun k v => if v then 1 else 0 '
        r'let InHull : \(k : Nat\) → Finset '+N+' → '+N+r' → Prop := fun k R x => '
        r'∃ c : '+N+r' → ZMod k, \(∑ p ∈ R, c p\) = 1 ∧ ∀ i, \(∑ p ∈ R, c p \* bit k \(p i\)\) = bit k \(x i\) '
        r'let hull : \(k : Nat\) → Finset '+N+' → Finset '+N+r' := fun k R => '
        r'@Finset.filter '+N+r' \(fun x => InHull k R x\) \(fun x => Classical.propDecidable \(InHull k R x\)\) Finset.univ ')
    REL=(r'let rel : Finset '+N+r' := (?P<rel>Finset.univ.filter \(fun p => \(\(∑ i : Fin @W@, if p i = true then 2 \^ \(i : Nat\) else 0 : Nat\) ∈ \(\{(?P<xs>[0-9, ]*)\} : Finset Nat\) ↔ \((?P<b>[01]) : Nat\) = 1\)\)) ')
    def build(t):
        # Bind the width at its first literal occurrence; later ones backreference it.
        return t.replace('@W@',r'(?P<n>\d+)',1).replace('@W@',r'(?P=n)')
    # Two literal desk layouts. Forward: bit/InHull/hull, rel, `rel = hull k rel`.
    # Reverse: rel, bit/InHull/hull, `hull k rel = rel` (no .symm in the proof).
    rev=False
    m=re.fullmatch(build(PRE+REL+r'rel = hull (?P<k>[234]) rel'),q)
    if not m:
        m=re.fullmatch(build(REL+PRE+r'hull (?P<k>[234]) rel = rel'),q)
        rev=True
    if not m:return None
    n=int(m['n']);k=int(m['k'])
    if not 1<=n<=7:return None
    xs={int(x) for x in m['xs'].split(',') if x.strip()}
    if any(x<0 or x>=1<<n for x in xs):return None
    points=tuple(x for x in range(1<<n) if (x in xs)==(m['b']=='1'))
    return (n,k,points,neg,m['rel'])+((True,) if rev else ())

def dot(w,x,k):return sum(a for i,a in enumerate(w) if x>>i&1)%k

@lru_cache(maxsize=24)
def weight_tables(n,k):
    # Each mask describes the Boolean assignments on which dot(w,x)=t.
    # Extend one coordinate by concatenating a shifted residue class.
    if n==0:return (((),(1,)+(0,)*(k-1)),)
    out=[]
    width=1<<(n-1)
    for w,ms in weight_tables(n-1,k):
        for a in range(k):
            out.append((w+(a,),tuple(ms[t]|(ms[(t-a)%k]<<width) for t in range(k))))
    return tuple(out)

def forms(n,k,points):
    """Enumerate annihilating forms and greedily cover outsiders."""
    R=sum(1<<x for x in points)
    outside=((1<<(1<<n))-1)^R
    if not outside:return []
    if not points:return [((0,)*n,1)]
    opts={}
    for w,ms in weight_tables(n,k):
        for t,m in enumerate(ms):
            if R&~m:continue
            b=outside&~m
            if b:opts.setdefault(b,(w,t))
    selected=[]
    while outside:
        if not opts:return None
        b=max(opts,key=lambda z:(z&outside).bit_count())
        if not b&outside:return None
        selected.append(opts[b]);outside&=~b
    return selected

def witness(n,k,points):
    """Incrementally generate the augmented subgroup in ZMod k^(n+1).
    Keep one sparse coefficient vector for every reached vector. Each new
    generator extends by disjoint cosets; no coefficient enumeration in
    the number of relation points.
    """
    if not points:return None
    # Incremental BFS is at most k^(n+1) states (<=65536).
    # Stop on first outsider with last augmented coordinate = 1.
    origin=(0,)*(n+1);span={origin:()}
    pointset=set(points)
    for p in points:
        v=tuple((p>>i)&1 for i in range(n))+(1,)
        if v in span:continue
        base=list(span.items());bases=set(span)
        for c in range(1,k):
            z=tuple(c*a%k for a in v)
            if z in bases:break
            for x,cs in base:
                y=tuple((a+b)%k for a,b in zip(x,z))
                if y in span:continue
                new=cs+((p,c),)
                if y[-1]==1 and all(a in (0,1) for a in y[:-1]):
                    xval=sum(a<<i for i,a in enumerate(y[:-1]))
                    if xval not in pointset:return xval,new
                span[y]=new
    return None

def audit(p,cert):
    n,k,R,neg=p[:4]
    if neg:
        x,co=cert
        return (x not in R and 0<=x<1<<n and
                len({p for p,a in co})==len(co) and
                all(p in R and 0<a<k for p,a in co) and
                sum(a for p,a in co)%k==1 and
                all(sum(a for p,a in co if p>>i&1)%k==(x>>i&1) for i in range(n)))
    return (all(len(w)==n and 0<=t<k and all(0<=a<k for a in w) and
                all(dot(w,x,k)==t for x in R) for w,t in cert) and
            all(x in R or any(dot(w,x,k)!=t for w,t in cert) for x in range(1<<n)))

@lru_cache(maxsize=4096)
def classify(n,k,R):
    c=forms(n,k,R)
    if c is not None:return False,tuple(c)
    w=witness(n,k,R)
    if w is not None:return True,w
    return None,None

def solve(p):
    neg,cert=classify(*p[:3])
    if neg is not p[3]:return None
    if not audit(p,cert):raise ValueError('independent certificate check failed')
    return cert

def helpers():
    import hashlib
    data=(HERE/'helpers.lean').read_bytes()
    if hashlib.sha256(data).hexdigest()!=HELPER_SHA:raise ValueError('helper digest mismatch')
    return data.decode()

HELPER_SHA='c7da1fd6573e5e2b049e174dfc0cf1c2f45ee0965446ef9be7a39210ffc903ed'

def emit(gid,statement,p,cert):
    if not re.fullmatch(r'L-lib-\d+',gid) or not audit(p,cert):raise ValueError('bad certificate')
    n,k,R,neg,rel=p[:5];rev=len(p)>5 and p[5];mod='PEqualNP.Outside.'+gid.replace('-','_');aux=mod+'_aux'
    head='import Mathlib\nimport PEqualNP.Defs\n\nnamespace '+aux+'\n\n'+helpers()+'\n\n'
    head+=f'def relation : Finset (Fin {n} → Bool) := {rel}\n'
    head+=f'def idx (p : Fin {n} → Bool) : Nat := ∑ i : Fin {n}, if p i = true then 2 ^ (i : Nat) else 0\n'
    opt='set_option maxRecDepth 100000 in\nset_option maxHeartbeats 20000000 in\n'
    if neg:
        x,cs=cert
        # The common 3-point certificate a+b-d avoids a large coefficient
        # table. It is an exact special case, including characteristic two.
        d=next((i for i,(p,c) in enumerate(cs) if c==k-1 and len(cs)==3
                and all(v==1 for j,(_,v) in enumerate(cs) if j!=i)),None)
        if d is not None:
            a,b=[p for j,(p,c) in enumerate(cs) if j!=d];z=cs[d][0]
            head+=f"""
def pointA : Fin {n} → Bool := fun i => Nat.testBit {a} i.val
def pointB : Fin {n} → Bool := fun i => Nat.testBit {b} i.val
def pointD : Fin {n} → Bool := fun i => Nat.testBit {z} i.val
def pointX : Fin {n} → Bool := fun i => Nat.testBit {x} i.val

{opt}lemma a_mem : pointA ∈ relation := by decide +kernel
{opt}lemma b_mem : pointB ∈ relation := by decide +kernel
{opt}lemma d_mem : pointD ∈ relation := by decide +kernel
{opt}lemma x_out : pointX ∉ relation := by decide +kernel
{opt}lemma affine_coord : ∀ i, bitval {k} (pointA i) + bitval {k} (pointB i) - bitval {k} (pointD i) = bitval {k} (pointX i) := by decide +kernel
"""
            tail=f"  intro h\n  exact {aux}.outside {k} relation pointA pointB pointD pointX a_mem b_mem d_mem x_out affine_coord h"+('' if rev else '.symm')+"\n"
        else:
            v=[dict(cs).get(i,0) for i in range(1<<n)]
            head+=f"""
def point : Fin {n} → Bool := fun i => Nat.testBit {x} i.val
def coeffs : List (ZMod {k}) := {v}
def coeff (p : Fin {n} → Bool) : ZMod {k} := coeffs.getD (idx p) 0

{opt}lemma point_out : point ∉ relation := by decide +kernel
{opt}lemma coeff_sum : (∑ p ∈ relation, coeff p) = 1 := by decide +kernel
{opt}lemma coeff_coord : ∀ i, (∑ p ∈ relation, coeff p * bt {k} (p i)) = bt {k} (point i) := by decide +kernel
"""
            tail=f'  intro h\n  exact {aux}.not_eq {aux}.relation {aux}.point {aux}.point_out {aux}.coeff {aux}.coeff_sum {aux}.coeff_coord '+('h' if rev else '(Eq.symm h)')+'\n'
    else:
        r=len(cert);ws=[list(w) for w,t in cert];ts=[t for w,t in cert]
        head+=f'''
def weights : List (List (ZMod {k})) := {ws}
def targets : List (ZMod {k}) := {ts}
def W (j : Fin {r}) (i : Fin {n}) : ZMod {k} := (weights.getD j.val []).getD i.val 0
def T (j : Fin {r}) : ZMod {k} := targets.getD j.val 0

{opt}lemma forms_hold : ∀ (j : Fin {r}) (p : Fin {n} → Bool), p ∈ relation → (∑ i, W j i * bt {k} (p i)) = T j := by decide +kernel
{opt}lemma forms_separate : ∀ x : Fin {n} → Bool, (∀ j : Fin {r}, (∑ i, W j i * bt {k} (x i)) = T j) → x ∈ relation := by decide +kernel
'''
        tail=f'  exact ({aux}.eq_of_forms {aux}.relation {aux}.W {aux}.T {aux}.forms_hold {aux}.forms_separate)'+('' if rev else '.symm')+'\n'
    stmt=statement.strip()
    # Lean's `let` saves its column; a first `let` mid-line makes later lines at
    # column 2 fail to parse. Statement tokens are compared whitespace-free.
    if rev:stmt=re.sub(r'\A((?:¬ )?\()?\s*',lambda m:(m.group(1) or '')+'\n',stmt)
    return head+f'\nend {aux}\n\nopen {aux} in\n'+opt+f'theorem {mod} : {stmt} := by\n'+tail

def matches(s):
    # Matching cheap and exact; generation still independently computes proof.
    p=parse(s)
    return p is not None and solve(p) is not None

def main():
    if len(sys.argv)!=4:return 2
    gid,sf,out=sys.argv[1:]
    s=Path(sf).read_text();p=parse(s)
    if p is None:return 3
    cert=solve(p)
    if cert is None:return 3
    Path(out).write_text(emit(gid,s,p,cert));return 0
if __name__=='__main__':sys.exit(main())
