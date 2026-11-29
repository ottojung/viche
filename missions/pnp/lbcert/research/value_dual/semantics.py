"""Reference model of size-preserving circuit duality with missing-wire reads.

The semantics follow public Defs/CircuitLowerBounds.lean (GateOp.eval,
Circuit.wires, Circuit.eval) and MetaComplexity.lean (FanInTwo).
No Lean compilation, no proof emission and no claim of kernel verification.
"""
from itertools import product
import random
from collections import Counter

OPS=("and","or","not")


def gate_value(op, bits):
    if op=="and":return all(bits)
    if op=="or":return any(bits)
    if op=="not":return not (bits[0] if bits else False)
    raise ValueError(op)


def wires(gates,x):
    values=list(x)
    for op,inputs in gates:
        values.append(gate_value(op,[values[i] if i<len(values) else False for i in inputs]))
    return values


def evaluate(gates,out,x):
    w=wires(gates,x)
    return w[out] if out<len(w) else False


def transform_gate(gate,live):
    """Original missing wire reads false; transformed existing wires are negated."""
    op,inputs=gate
    assert op in OPS and len(inputs)<=2 and all(type(i) is int and i>=0 for i in inputs)
    if op=="and":
        if any(i>=live for i in inputs):
            return ("and",()) # complement of an AND with a false operand
        return ("or",tuple(inputs))
    if op=="or":
        return ("and",tuple(i for i in inputs if i<live))
    if inputs and inputs[0]<live:
        return ("not",(inputs[0],))
    return ("or",()) # original NOT of missing/default false is true


def transform(n,gates,out):
    if not 0<=out<n+len(gates):
        raise ValueError("output missing: cannot assert exact dual size for constant false")
    return [transform_gate(g,n+j) for j,g in enumerate(gates)],out


def check(n,gates,out):
    dual,out2=transform(n,gates,out)
    assert len(dual)==len(gates)
    assert all(op in OPS and len(args)<=2 and all(i<n+j for i in args)
               for j,(op,args) in enumerate(dual))
    for x in product((False,True),repeat=n):
        neg=tuple(not v for v in x)
        old=wires(gates,neg);new=wires(dual,x)
        assert new==[not v for v in old], (n,gates,out,x)
        assert evaluate(dual,out2,x)==(not evaluate(gates,out,neg))
    return 1<<n


def gate_options(live):
    # Include the first two invalid indexes, repeated operands, empty and
    # two-input NOTs (the second operand is ignored in upstream semantics).
    for op in OPS:
        for arity in range(3):
            for args in product(range(live+2),repeat=arity):
                yield op,args


def exhaustive():
    counts=Counter()
    for n in range(3):
        for g0 in gate_options(n):
            for size,gates in [(1,[g0])]+[(2,[g0,g1]) for g1 in gate_options(n+1)]:
                for out in range(n+size):
                    counts["circuits"]+=1
                    counts["assignments"]+=check(n,gates,out)
        for out in range(n):
            counts["circuits"]+=1;counts["assignments"]+=check(n,[],out)
    return dict(counts)


def randomized(count=2000,seed=2911):
    rng=random.Random(seed);counts=Counter()
    for _ in range(count):
        n=rng.randrange(7);size=rng.randrange(1,25)
        gates=[(rng.choice(OPS),tuple(rng.randrange(n+j+4)
                  for _ in range(rng.randrange(3)))) for j in range(size)]
        out=rng.randrange(n+size)
        counts["circuits"]+=1;counts["assignments"]+=check(n,gates,out)
    # Crucial negative control: size zero constant false via missing output
    # is not equivalent to size zero constant true on every assignment.
    try:transform(1,[],1)
    except ValueError:pass
    else:raise AssertionError("missing output accepted")
    return dict(counts)


if __name__=="__main__":
    print("exhaustive",exhaustive())
    print("randomized",randomized())
