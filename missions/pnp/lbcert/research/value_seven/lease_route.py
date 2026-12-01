"""Bounded candidate portfolio for an exact, already acquired seven-input packet.

No lease mutation, compiler, network or publication. A numerical match is
accepted only when an actual complete candidate passes static validation.
"""
from pathlib import Path
import sys
import time

from census7 import FULL, audit, low, unate, upper
from census import QueryFloors, accepted
import binary
import emit7

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'value_factor'))
import factoring
import rewrite
from missions.pnp import validate, value


def binary_bound(t):
    if not 0<t<FULL:
        return None
    p=unate(t)
    if p not in ([0]*7,[1]*7):
        return None
    negated=p==[1]*7
    m=t^(FULL if negated else 0)
    terms=binary.ge.bounds.normalize(x for x in range(128) if m>>x&1)
    return binary.ge.bounds.lower(terms)[0]+int(negated)


def portfolio(t, seconds, target=None):
    end=time.monotonic()+seconds
    polarity=unate(t)
    w=None
    if polarity==[0]*7:
        w=factoring.synthesize(t,7,seconds=min(.2,seconds/2),trials=64)
    elif polarity==[1]*7:
        w=factoring.decreasing(t,7,seconds=min(.2,seconds/2),trials=64)
    if w:
        w=rewrite.rewrite(7,*w,seconds=min(.15,seconds/3))
        if not audit(t,*w):
            raise ValueError("constructive portfolio replay failed")
        if target is not None and len(w[0])<=target:
            return w
    left=end-time.monotonic()
    if left>.05 and polarity is not None:
        other=upper(t,left/2)
        if other and (w is None or len(other[0])<len(w[0])):
            w=rewrite.rewrite(7,*other,seconds=min(.15,left/3))
    if w and not audit(t,*w):
        raise ValueError("constructive portfolio replay failed")
    return w


def decomposition(t, target, seconds):
    """Additional bounded constructive search; only exact audited matches."""
    if target is None or seconds <= 0:
        return None
    folder=Path(__file__).resolve().parent.parent/'functional_decomp'
    if str(folder) not in sys.path:sys.path.insert(0,str(folder))
    import decomp
    import two_bit
    end=time.monotonic()+seconds
    for cls in (decomp.Solver,two_bit.Solver):
        left=end-time.monotonic()
        if left<.03:break
        w=cls().witness(7,t,min(seconds/2,left))
        if w:
            w=rewrite.rewrite(7,*w,seconds=min(.08,max(0,end-time.monotonic())))
            if not audit(t,*w):raise ValueError("decomposition replay failed")
            if len(w[0])<target:raise ValueError("inconsistent decomposition upper")
            if len(w[0])==target:return w
    return None


def candidate(packet, t, mirror, revision, seconds, binary_only=False, cache=None, fallback_seconds=0):
    p=value.packet(packet)
    q=dict(gid=p['id'],table=t,max=p['value_max'],imports=p['imports'],
           template=p['template'],file_form=p['file_form'],value_holes=p['value_holes'])
    b=binary_bound(t)
    w=portfolio(t,seconds,b)
    if b is not None and (w is None or len(w[0])>b) and fallback_seconds>0:
        extra=decomposition(t,b,min(fallback_seconds,2.0))
        if extra is not None:w=extra
    k=len(w[0]) if w is not None else None
    detail=dict(status="unknown",upper=k,binary_lower=b,revision=revision,
                local_lean_checked=False)
    if k is None or k>p['value_max']:
        return detail,None
    q.update(upper=k,witness=w,polarity=unate(t))
    if b is not None and k<b:
        raise ValueError("inconsistent binary lower and replayed upper")
    routes=[]
    if k==b:
        routes.append(("binary",lambda:binary.build(q)))
    # A capped finite search closes bounds that gate elimination misses.
    # Keep it out of optimistic fast posting until managed Lean evidence.
    if not routes and not binary_only and b is not None and seconds>=2 and "PEqualNP.Defs" in p["imports"]:
        import live_exact
        result,source=live_exact.candidate(q,seconds=min(2,seconds))
        detail["live_screen"]=result
        if source is not None:
            routes.append(("live-exact",lambda:source))
    if not routes and not binary_only:
        rev,num,facts,skips=accepted(mirror,revision,cache=cache)
        floors=QueryFloors(facts)
        lower,chain=low(floors,t)
        detail.update(revision=rev,lower=lower,source_files=num,
                      source_facts=len(facts),skipped=skips)
        if k<lower:
            raise ValueError("inconsistent restriction lower and replayed upper")
        method="restriction"
        if k>lower and (b is None or lower>=b):
            folder=Path(__file__).resolve().parent.parent/'restriction_extension'
            if str(folder) not in sys.path:sys.path.insert(0,str(folder))
            from extend import matching
            extra=matching(mirror,t,lower,floors,facts,seconds=min(.8,seconds))
            if extra:
                w,chain=extra
                k=len(w[0])
                if k!=lower or not audit(t,*w):
                    raise ValueError("restriction extension inconsistent")
                q.update(upper=k,witness=w)
                detail.update(upper=k)
                method="restriction-extension"
        # Optional constructive fallback; never on binary-only posting.
        if k==lower+1 and seconds>=2 and chain and chain[-1]['kind']=="source":
            folder=Path(__file__).resolve().parent.parent/'sat_prefix'
            if str(folder) not in sys.path:sys.path.insert(0,str(folder))
            from sat_prefix import improve
            extra=improve(7,t,w,lower,seconds=min(seconds,12),seed=1001)
            if extra:
                if len(extra[0])!=lower or not audit(t,*extra):
                    raise ValueError("SAT completion replay failed")
                w=extra;k=lower;method="sat-prefix"
                q.update(upper=k,witness=w);detail.update(upper=k)
        if k==lower and chain and chain[-1]['kind']=="source":
            q.update(lower=lower,chain=chain)
            routes.append((method,lambda:emit7.build(mirror,rev,q)))
    for name,build in routes:
        try:
            meta,data,digest=build()
            exact=value.concrete(p,k)
            if (meta['module'],meta['file'],meta['statement']) != (exact['module'],exact['path'],exact['statement']):
                raise ValueError("emitter and lease binder disagree")
            if validate.validate(meta,data)!=digest:
                raise ValueError("candidate digest mismatch")
        except (ValueError,validate.InvalidCandidate) as exc:
            detail.update(status="unsupported",reason=str(exc)[:300])
            continue
        detail.update(status="candidate",value=k,lower=k,method=name,
                      sha256=digest,bytes=len(data))
        return detail,data
    return detail,None
