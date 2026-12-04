"""Constructive one-gate extension from independently replayed restriction witnesses."""
from itertools import permutations
import re, time
from functools import lru_cache

@lru_cache(16)
def masks(n):
    return tuple(sum((x>>i&1)<<x for x in range(1<<n)) for i in range(n))

def replay(n,gates,out):
    w=list(masks(n));full=(1<<(1<<n))-1
    for op,args in gates:
        if any(type(i)!=int or not 0<=i<len(w) for i in args):raise ValueError("invalid input")
        if op=="and" and len(args)==2:w.append(w[args[0]]&w[args[1]])
        elif op=="or" and len(args)==2:w.append(w[args[0]]|w[args[1]])
        elif op=="not" and len(args)==1:w.append(full^w[args[0]])
        else:raise ValueError("invalid operation")
    if type(out)!=int or not 0<=out<len(w):raise ValueError("invalid output")
    return w[out]

def extract(src,n,t,k):
    """Recognize literal named circuits and gate lists; replay every row."""
    if re.search(r'[\u0400-\u052f]',src):return []
    prefix=r'(?:PEqualNP\.CircuitLowerBounds\.)?'
    pat=r'(?m)^\s*(?:private\s+)?def\s+\w+\s*:\s*'+prefix+r'Circuit\s*:=\s*⟨\[(.*?)\]\s*,\s*(\d+)\s*⟩'
    gate=r'⟨\s*(?:'+prefix+r'GateOp)?\.(and|or|not)\s*,\s*\[([\d,\s]*)\]\s*⟩'
    out=[]
    def add(parts,output):
        if re.sub(gate,'',parts).replace(',','').strip():return
        try:
            gates=[(m[1],tuple(map(int,m[2].split(','))) if m[2].strip() else ())
                   for m in re.finditer(gate,parts)]
            o=int(output)
            if len(gates)==k and replay(n,gates,o)==t:out.append((tuple(gates),o))
        except (ValueError,OverflowError):pass
    for m in re.finditer(pat,src,re.S):add(m[1],m[2])
    # Accepted files sometimes define a literal List Gate and construct the
    # Circuit directly at the theorem's upper witness. No Lean evaluation:
    # even an ambiguous reference cannot pass without exact independent replay.
    lists=r'(?m)^\s*(?:private\s+)?def\s+(\w+)\s*:\s*List\s+'+prefix+r'Gate\s*:=\s*\[(.*?)\]\s*(?=\n|$)'
    for m in re.finditer(lists,src,re.S):
        for output in set(re.findall(r'⟨\s*'+re.escape(m[1])+r'\s*,\s*(\d+)\s*⟩',src)):
            add(m[2],output)
    return list(dict.fromkeys(out))


def lift(n,gates,out,target,p,deadline):
    """Map the n-1 source inputs to target positions except the new input p."""
    inds=tuple(i for i in range(n) if i!=p)
    for perm in permutations(inds):
        if time.monotonic()>deadline:return
        def wire(i):return perm[i] if i<n-1 else i+1
        gs=[(op,tuple(wire(i) for i in args)) for op,args in gates]
        o=wire(out)
        if replay(n,gs,o)==target:yield gs,o

def fixed(n,t,p,b):
    mask=masks(n)[p]
    return ((t&mask)|((t&mask)>>(1<<p))) if b else ((t&~mask)|((t&~mask)<<(1<<p)))

def extend(n,gates,out,t,p,b,deadline=float('inf')):
    """Insert one neutral gate on any wire and redirect any subset of its uses.

    For b=0 the inserted gate is OR; for b=1 it is AND. Restricting the
    new input to b collapses that gate. All returned circuits are replayed.
    Search includes input fanout, internal fanout, and final output.
    """
    op="and" if b else "or"
    uses={i:[] for i in range(n+len(gates))}
    for j,(_,args) in enumerate(gates):
        for a,i in enumerate(args):uses[i].append((j,a))
    uses[out].append((len(gates),0))
    for v,refs in uses.items():
        if v==p or not refs:continue
        if time.monotonic()>deadline:return None
        pos=max(0,v-n+1)
        w=n+pos
        # Insert immediately after definition, before every possible use.
        def shift(i):return i+(i>=w)
        base=[(a,[shift(i) for i in args]) for a,args in gates]
        base.insert(pos,(op,[shift(v),p]))
        for bits in range(1,1<<len(refs)):
            if time.monotonic()>deadline:return None
            gs=[(a,list(args)) for a,args in base];o=shift(out)
            for j,(ix,arg) in enumerate(refs):
                if bits>>j&1:
                    if ix==len(gates):o=w
                    else:gs[ix+(ix>=pos)][1][arg]=w
            if replay(n,gs,o)==t:return gs,o
    return None

def solve(n,t,p,b,source,witness,seconds=.5):
    gs,o=witness
    if replay(n-1,gs,o)!=source:raise ValueError("source mismatch")
    end=time.monotonic()+seconds
    for g,q in lift(n,gs,o,fixed(n,t,p,b),p,end):
        w=extend(n,g,q,t,p,b,end)
        if w:return w
        if time.monotonic()>end:break
    return None


def matching(mirror, t, lower, floors, facts, seconds=.6):
    """Return a replayed matching witness and its direct restriction chain.

    Only used for acquired research, never in the time-critical binary path.
    Source proof bodies are separately verified by the existing emitter.
    """
    import subprocess
    from census import active, restrict
    if seconds<=0 or len(active(t,7))!=7:
        return None
    end=time.monotonic()+seconds
    children={}
    for p in range(7):
        for b in (False,True):
            child=restrict(t,p,b,7)
            if len(active(child,6))!=6:continue
            key=floors.orbits.canon(child,6)
            children.setdefault(key,[]).append((p,b,child))
    for key,rows in children.items():
        for p,b,child in rows:
            left=end-time.monotonic()
            if left<=0:return None
            if hasattr(floors,"candidates"):
                candidates=floors.candidates(child,6)
            else:
                candidates=(f for f in facts if f['kind']=='exact' and f['n']==6
                            and f['lower']+1==lower and floors.orbits.canon(f['table'],6)==key)
            for f in candidates:
                left=end-time.monotonic()
                if left<=0:return None
                if f['kind']!='exact' or f['n']!=6 or f['lower']+1!=lower:continue
                try:
                    src=subprocess.check_output(['git','--git-dir='+str(mirror),'cat-file','blob',f['blob']],text=True,timeout=max(.01,left))
                except (subprocess.TimeoutExpired,subprocess.CalledProcessError):
                    continue
                for w in extract(src,6,f['table'],f['lower']):
                    left=end-time.monotonic()
                    if left<=0:return None
                    lifted=solve(7,t,p,b,f['table'],w,seconds=min(.08,left))
                    if lifted is None:continue
                    if len(lifted[0])!=lower or replay(7,*lifted)!=t:
                        raise ValueError('restriction extension replay failed')
                    chain=[dict(kind='restriction',table=t,n=7,i=p,b=b,child=child),
                           dict(kind='source',table=child,n=6,fact=f)]
                    return lifted,chain
    return None
