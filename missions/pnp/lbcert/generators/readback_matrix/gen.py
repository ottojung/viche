"""Reviewed readback matrix candidate generation and canonical audit.

Proof shape independently reproduced from merged L-meta-72955 and L-meta-74011
(Apache-2.0). Only a later kernel check establishes a checked receipt.
"""
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[5]))
from missions.pnp.lbcert.generators.promise import gen as promise

HEAD = re.compile(
    r'∃ C : PEqualNP\.CircuitLowerBounds\.Circuit, '
    r'PEqualNP\.MetaComplexity\.(Monotone2|FanInTwo) C ∧ '
    r'PEqualNP\.MetaComplexity\.NestedCover\.ReadsBack (\d+) C ∧ '
    r'C\.size ≤ (\d+) ∧ PEqualNP\.Represents\.Represents '
    r'\(fun ([uvij]) ([uvij]) : Fin (\d+) => '
    r'(?:Nat\.testBit (\d+)|\((\d+) : ℕ\)\.testBit) '
    r'\((\d+) \* \4\.val \+ \5\.val\)\) C')


def parse(statement):
    s = ' '.join(statement.split())
    s = re.sub(r'fun \(([uvij]) : Fin (\d+)\) \(([uvij]) : Fin \2\) =>',
               r'fun \1 \3 : Fin \2 =>', s)
    m = HEAD.fullmatch(s)
    if not m:
        return None
    pred, reads, k, x, y, n, mask1, mask2, stride = m.groups()
    n, reads, k, stride = int(n), int(reads), int(k), int(stride)
    mask = int(mask1 or mask2)
    if x == y or reads != 2*n or stride != n or not (1 <= n <= 7 and 0 <= k <= 64):
        return None
    if mask >= 1 << (n*n):
        return None
    return ("matrix", n, n, k, mask, pred), reads


def matches(statement):
    return parse(statement) is not None


def valid(p, solution):
    try:
        gates, out = solution
        n, rows, target = promise.domain(p)
        if type(out) is not int or not 0 <= out < n+len(gates) or len(gates)>p[3]:
            return False
        for j,(op,args) in enumerate(gates):
            if op not in ("and","or","not") or len(args)>2:
                return False
            if op=="not" and (p[-1]!="FanInTwo" or len(args)!=1):
                return False
            if any(type(a) is not int or not 0<=a<n+j for a in args):
                return False
        return promise.evaluate(n,rows,gates,out)==target
    except (TypeError,ValueError,IndexError,AssertionError):
        return False


def lean_witness(p, source):
    sol=promise.lean_witness(p,re.sub(r"⟨\s*\[\s*", "⟨[",source))
    return sol if sol is not None and valid(p,sol) else None


def emit(gid, statement, p, reads, solution):
    if not re.fullmatch(r"L-(?:meta|lib)-[0-9]+", gid):
        raise ValueError("unsupported gap id")
    if parse(statement) != (p, reads) or not valid(p, solution):
        raise ValueError('invalid readback witness')
    mod = "PEqualNP.Outside." + gid.replace("-", "_")
    aux = mod + '_aux'
    gates, out = solution
    n = p[1] + p[2]
    gl = ',\n    '.join('⟨.%s, [%s]⟩' % (op, ', '.join(map(str, args))) for op, args in gates)
    pred = p[-1]
    fit = ("  intro g hg\n  simp [witness] at hg" if not gates else
           "  intro g hg\n  simp only [witness, List.mem_cons, List.not_mem_nil, or_false] at hg\n  rcases hg with "
           + " | ".join(["rfl"]*len(gates)) + " <;> simp")
    return '''import Mathlib
import PEqualNP.Defs

namespace {aux}
open PEqualNP.CircuitLowerBounds PEqualNP.MetaComplexity

def witness : Circuit := ⟨[
    {gl}
  ], {out}⟩

lemma fit : {pred} witness := by
{fit}

lemma reads : PEqualNP.MetaComplexity.NestedCover.ReadsBack {n} witness := by
  unfold PEqualNP.MetaComplexity.NestedCover.ReadsBack PEqualNP.MetaComplexity.NestedCover.gateAt
  decide +kernel

end {aux}

theorem {mod} : {statement} := by
  exact ⟨{aux}.witness, {aux}.fit, {aux}.reads, by decide, by decide +kernel⟩
'''.format(aux=aux, gl=gl, out=out, pred=pred, fit=fit, n=n, mod=mod, statement=statement.strip())



def library():
    try:
        return json.loads(Path(__file__).with_name("witnesses.json").read_text())["entries"]
    except FileNotFoundError:
        return []


def transpose(p, sol):
    _,n,m,k,mask,pred=p
    target=("matrix",m,n,k,sum(((mask>>(i*m+j))&1)<<(j*n+i)
                               for i in range(n) for j in range(m)),pred)
    gates,out=sol
    def wire(w):
        return w+m if w<n else w-n if w<n+m else w
    return target, ([(op,[wire(a) for a in args]) for op,args in gates],wire(out))


def signature(p):
    _,n,m,_,mask,_=p
    rows=tuple(sorted(((mask>>(i*m))&((1<<m)-1)).bit_count() for i in range(n)))
    cols=tuple(sorted(sum((mask>>(i*m+j))&1 for i in range(n)) for j in range(m)))
    return rows,cols


def lookup(p, entries):
    key,_=promise.iso_key(p)
    sig=signature(p)
    for entry in entries:
        source=tuple(entry["problem"]);sol=entry["solution"]
        if source[1:3]!=p[1:3] or len(sol[0])>p[3]:
            continue
        if p[-1]=="Monotone2" and any(op=="not" for op,_ in sol[0]):
            continue
        ss=signature(source)
        if ss!=sig and ss[::-1]!=sig:
            continue
        if not valid(source,sol):
            continue
        for q,t in ((source,sol),transpose(source,sol)):
            if signature(q)!=sig or promise.iso_key(q)[0]!=key:
                continue
            transported=promise.transport(q,p,t)
            if transported is not None and valid(p,transported):
                return transported
    return None


def main():
    if len(sys.argv)!=4:return 2
    gid,sf,out=sys.argv[1:]
    statement=Path(sf).read_text().strip()
    q=parse(statement)
    if q is None:return 3
    p,reads=q
    budget=max(.05,min(6.,float(os.environ.get("PNP_GENERATOR_BUDGET_SECONDS","6"))))
    try:sketch=Path(sf+".sketch").read_text()[:65537]
    except OSError:sketch=""
    sol=(lookup(p,library()) or promise.sketch_witness(p,sketch)
         or promise.heuristic(p,seconds=min(.5,budget/4))
         or promise.matrix_mixed(p,seconds=min(.25,budget/4))
         or promise.small_formula(p)
         or promise.synth_sat(p,seconds=max(.05,budget-1)))
    if sol is None:return 3
    if not valid(p,sol):
        if p[4]==0 and p[3]>=1:
            sol=([("or",[])],p[1]+p[2])
        else:return 3
    Path(out).write_text(emit(gid,statement,p,reads,sol))
    return 0


if __name__=="__main__":sys.exit(main())
