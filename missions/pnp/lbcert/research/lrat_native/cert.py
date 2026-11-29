"""Translate native, ordered RUP LRAT hints to Lean checkW tokens.

The solver is untrusted. Only dependency-closed, independently replayed
certificates are returned. RAT steps are explicitly unsupported.
"""
import json
from pathlib import Path
import subprocess
import resource
import tempfile

MAX_BYTES=64*1024*1024

def lit(x):
    if x==0:raise ValueError("zero literal")
    return 2*x if x>0 else 2*(-x)+1

def minimize_clause(C,h,lookup):
    """Derive a subclause using only the backward conflict cone."""
    base=set(C);false=set(base);units=[];conflict=None
    for i in h:
        D=set(lookup(i));diff=D-false
        if not diff:
            conflict=(i,D);break
        if len(diff)!=1:raise ValueError("non-unit LRAT hint")
        u=next(iter(diff));units.append((i,D,u));false.add(u^1)
    if conflict is None:raise ValueError("missing LRAT conflict")
    key,need=conflict;kept=[key]
    for i,D,u in reversed(units):
        if (u^1) in need and (u^1) not in base:
            need.remove(u^1);need.update(D-{u});kept.append(i)
    if not need<=base:raise ValueError("unresolved conflict dependency")
    # Replay independently from the strengthened clause.
    C=tuple(sorted(need));false=set(C);newh=[]
    for i in reversed(kept):
        diff=set(lookup(i))-false;newh.append(i)
        if not diff:return C,newh
        if len(diff)!=1:raise ValueError("minimized hint is not unit")
        false.add(next(iter(diff))^1)
    raise ValueError("minimized conflict missing")


def read_proof(path,formula,strengthen=False):
    if path.stat().st_size>MAX_BYTES:raise ValueError("proof too large")
    db={i:tuple(c) for i,c in enumerate(formula,1)}
    added={};root=None
    with path.open() as f:
        for line in f:
            w=line.split()
            if not w or w[0]=="c":continue
            if len(w)>1 and w[1]=="d":continue # retained clauses stay sound
            a=list(map(int,w))
            key=a[0]
            if key<=0 or key in db or key in added:
                raise ValueError("bad LRAT key")
            try:
                k=a.index(0,1);end=a.index(0,k+1)
            except ValueError:raise ValueError("missing separator")
            if end!=len(a)-1:raise ValueError("unexpected trailing proof fields")
            C=tuple(lit(x) for x in a[1:k]);h=a[k+1:end]
            if not h or any(i<=0 for i in h):
                raise ValueError("unsupported non-RUP step")
            if any(i not in db and i not in added for i in h):
                raise ValueError("unknown or forward hint")
            if strengthen:
                C,h=minimize_clause(C,h,lambda i:db[i] if i in db else added[i][0])
            added[key]=(C,h)
            if not C:
                root=key;break
    if root is None:raise ValueError("no empty clause")
    used=set();pending=[root]
    while pending:
        k=pending.pop()
        if k in used:continue
        used.add(k)
        if k in added:pending.extend(added[k][1])
    initial=sorted(k for k in used if k in db)
    order=[k for k in added if k in used]
    mapping={k:i for i,k in enumerate(initial+order)}
    fk=[0]*len(formula)
    for k in initial:fk[k-1]=mapping[k]+1
    tokens=[]
    def clause(k):return db[k] if k in db else added[k][0]
    for k in order:
        C,h=added[k];false=set(C);t=[mapping[k],*C,0];closed=False
        for i in h:
            D=set(clause(i));diff=D-false
            t.append(mapping[i])
            if not diff:
                closed=True;break
            if len(diff)!=1:raise ValueError("hint is not unit")
            u=next(iter(diff));t.append(u);false.add(u^1)
        if not closed:raise ValueError("no RUP conflict")
        tokens.extend(t)
    if not replay(formula,fk,tokens):raise ValueError("independent replay failed")
    return fk,tokens,len(initial),len(order)

def replay(formula,fk,tokens):
    """Direct port of the checker's token state, independent of LRAT parsing."""
    if len(formula)!=len(fk) or any(type(q) is not int or q<0 for q in fk):return False
    positive=[q for q in fk if q]
    if len(set(positive))!=len(positive):return False
    db={q-1:set(c) for c,q in zip(formula,fk) if q>0}
    key=None;reading=True;C=set();F=set();pending=set()
    for x in tokens:
        if type(x) is not int or x<0:return False
        if reading:
            if key is None:
                if x in db:return False
                key=x
            elif x==0:reading=False;F=set(C)
            else:C.add(x)
        elif pending:
            if pending!={x}:return False
            F.add(x^1);pending=set()
        else:
            D=db.get(x)
            if D is None:return False
            pending=D-F
            if not pending:
                if not C:return True
                db[key]=C;key=None;reading=True;C=set();F=set()
    return False

def pack(tokens,chunk=1023):
    if not tokens or any(type(x) is not int or x<0 for x in tokens) or not 1<=chunk<=1023:raise ValueError("empty or oversized chunk")
    width=max(1,max(tokens).bit_length());words=[]
    for i in range(0,len(tokens),chunk):
        part=tokens[i:i+chunk];word=1
        for x in reversed(part):word=(word<<width)|x
        words.append(word)
    return width,words

def unpack(width,words):
    if type(width) is not int or not 1<=width<=64:raise ValueError("invalid width")
    result=[]
    for w in words:
        if type(w) is not int or w<1:raise ValueError("invalid word")
        for _ in range(1024):
            if w==1:break
            result.append(w&((1<<width)-1));w>>=width
        else:raise ValueError("missing sentinel")
    return result

def solve(formula,solver,seconds,plain=True,seed=None,strengthen=False):
    if not 0<seconds<=600 or len(formula)>2_000_000:raise ValueError("bounds")
    if not formula or any(not c or any(not isinstance(x,int) or x<2 for x in c) for c in formula):
        raise ValueError("invalid formula literals")
    with tempfile.TemporaryDirectory(prefix="viche-lrat-") as tmp:
        d=Path(tmp);cnf=d/"f.cnf";proof=d/"p.lrat"
        with cnf.open("w") as f:
            print("p cnf",max(x//2 for c in formula for x in c),len(formula),file=f)
            for c in formula:
                print(*(x//2 if x%2==0 else -(x//2) for x in c),0,file=f)
        def limit():
            resource.setrlimit(resource.RLIMIT_FSIZE,(MAX_BYTES,MAX_BYTES))
        args=[str(solver)]+(["--plain"] if plain else [])
        if seed is not None:
            if type(seed) is not int or not 0<=seed<=2_000_000_000:raise ValueError("bad seed")
            args += ["--shuffle","--shufflerandom","--seed="+str(seed)]
        args += ["--lrat","--no-binary","-q",str(cnf),str(proof)]
        try:
            r=subprocess.run(args, timeout=seconds,capture_output=True,text=True,preexec_fn=limit)
        except subprocess.TimeoutExpired:
            return None,"timeout"
        if r.returncode==10:return None,"sat"
        if r.returncode!=20:return None,"solver error "+str(r.returncode)
        fk,tokens,ni,nd=read_proof(proof,formula,strengthen=strengthen)
        width,words=pack(tokens)
        if unpack(width,words)!=tokens or not replay(formula,fk,unpack(width,words)):
            raise ValueError("packing audit failed")
        return dict(fk=fk,width=width,words=[hex(w) for w in words],tokens=len(tokens),
                    used_inputs=ni,derived=nd,raw_proof_bytes=proof.stat().st_size),"unsat"

if __name__=="__main__":
    import sys
    data=json.loads(Path(sys.argv[1]).read_text())
    result,status=solve(data,sys.argv[2],float(sys.argv[3]))
    print(status,{k:v for k,v in (result or {}).items() if k not in ("fk","words")})
    if result:Path(sys.argv[4]).write_text(json.dumps(result))
