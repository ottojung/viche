"""Exact byte reproduction for ordinary exact-unit source staging.

No compilation, receipts, acquisition or publication. The candidate provides
only a proposed integer, literal circuit and optional pinned source hint.
The public packet and public Git tree determine the actual theorem.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from .. import config, value, value_research, validate

ENGINE = value_research.ENGINE.parent / "value_seven"
THEOREM = r"(?m)^theorem (PEqualNP\.Outside\.V_[A-Za-z0-9_]+__k([0-9]+))\s*:"
WITNESS = r"(?m)^def targetWitness : Circuit := ⟨\[(.*?)\]\s*,\s*(\d+)\s*⟩"
GATE = r"⟨\s*GateOp\.(and|or|not)\s*,\s*\[([\d,\s]*)\]\s*⟩"
SOURCE = r"(?m)^-- Exact base (lean/PEqualNP/Outside/(V_meta_\d+__k(\d+))\.lean) blob ([0-9a-f]{40})\.$"


def packet_digest(packet):
    raw = json.dumps(value.packet(packet), sort_keys=True, ensure_ascii=False,
                     separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def engines():
    if str(ENGINE) not in sys.path:
        sys.path.insert(0, str(ENGINE))
    import binary
    import census7
    import census
    import emit7
    return binary, census7, census, emit7


def identity(packet, raw):
    """Derive candidate k, then independently construct exact desk metadata."""
    p = value.packet(packet)
    if not isinstance(raw, bytes) or not 0 < len(raw) <= config.MAX_FILE_BYTES:
        raise ValueError("invalid candidate size")
    src = raw.decode("utf-8")
    if re.search(r"[\u0400-\u052f]", src):
        raise ValueError("unsupported source language")
    matches = list(re.finditer(THEOREM, src))
    if len(matches) != 1:
        raise ValueError("ambiguous value theorem")
    k = int(matches[0][2])
    bound = value.concrete(p, k)
    if matches[0][1] != bound["module"]:
        raise ValueError("value module mismatch")
    meta = dict(id=p["id"], file=bound["path"], module=bound["module"],
                statement=bound["statement"], imports=p["imports"])
    validate.validate(meta, raw)
    return meta, dict(value=k, packet_sha256=packet_digest(p))


def witness(src, k):
    rows = list(re.finditer(WITNESS, src, re.S))
    if len(rows) != 1:
        raise ValueError("ambiguous literal target witness")
    m = rows[0]
    if re.sub(GATE, "", m[1]).replace(",", "").strip():
        raise ValueError("nonliteral target witness")
    gates = []
    for op, args in re.findall(GATE, m[1]):
        gates.append((op, [int(x) for x in args.split(",")] if args.strip() else []))
    if len(gates) != k:
        raise ValueError("literal witness size mismatch")
    return gates, int(m[2])


def source_fact(mirror, base, match, census):
    if not re.fullmatch(r"[0-9a-f]{40}", base):
        raise ValueError("unpinned public revision")
    path, mod, k, blob = match.groups()
    git = ["git", "--git-dir=" + str(mirror)]
    got = subprocess.check_output(git + ["rev-parse", base + ":" + path],
                                  text=True, timeout=10).strip()
    if got != blob:
        raise ValueError("source hint not present at pinned base")
    data = subprocess.check_output(git + ["cat-file", "blob", blob], timeout=10)
    if len(data) > config.MAX_FILE_BYTES:
        raise ValueError("source proof exceeds allowed size")
    facts, _ = census.extract(data.decode("utf-8"), len(data), blob, path, mod, int(k))
    matches = [f for f in facts if f["kind"] == "exact" and f["n"] == 6]
    if len(matches) != 1:
        raise ValueError("not an exact six-input source")
    return matches[0]


def audit_residual(p, raw, meta, info):
    """Reconstruct the current reviewed finite-search source byte for byte.

    A matching emitter does not assert Lean checking. The emitted proof must
    still discharge its lower bounds and witness replay in the normal checker.
    """
    from .research.residual5 import emit, library as five
    from .research.residual6 import library as six
    try:
        t = value_research.table_of(p, 6)
        n = 6
    except ValueError:
        t = value_research.table_of(p, 7)
        n = 7
    if "PEqualNP.Defs" not in p["imports"] or five.polarity(t,n) is None:
        raise ValueError("unsupported residual packet")
    w = witness(raw.decode(), info["value"])
    for lib in ([five.default()] if n==6 else [five.default(),six.default()]):
        try:
            expected_meta, expected, _ = emit.build_value(p,n,w,lib)
        except (ValueError,validate.InvalidCandidate):
            continue
        if expected_meta==meta and expected==raw:
            return meta,info
    raise ValueError("not canonical residual bytes")


def audit(packet, raw, mirror=None, base=None):
    """Accept only reproducible canonical exact-value source bytes."""
    meta, info = identity(packet, raw)
    p = value.packet(packet)
    k = info["value"]
    if b"-- Adapted from public merged L-meta-27460, Apache-2.0." in raw:
        return audit_residual(p,raw,meta,info)
    try:
        t = value_research.table_of(p, 6)
    except ValueError:
        t = value_research.table_of(p, 7)
    else:
        return audit_six(p, raw, mirror, base, meta, info, t)
    binary, c7, census, emit7 = engines()
    src = raw.decode("utf-8")
    w = witness(src, k)
    if not c7.audit(t, *w):
        raise ValueError("target witness does not replay")
    q = dict(gid=p["id"], table=t, max=p["value_max"], imports=p["imports"],
             template=p["template"], file_form=p["file_form"],
             value_holes=p["value_holes"], upper=k, witness=w)
    if len(re.findall(SOURCE, src)) == 0:
        expected_meta, expected, _ = binary.build(q)
        if expected_meta != meta or expected != raw:
            raise ValueError("not canonical binary bytes")
        return meta, info
    hits = list(re.finditer(SOURCE, src))
    if len(hits) != 1 or mirror is None or base is None:
        raise ValueError("ambiguous or unpinned source")
    f = source_fact(mirror, base, hits[0], census)
    if f["lower"] + 1 != k or len(census.active(t, 7)) != 7:
        raise ValueError("not a single essential restriction bound")
    # A textual source reference is only a search hint. Independently
    # enumerate restrictions, exact permutations and reconstruct bytes.
    orb = census.Orbits()
    key = orb.canon(f["table"], 6)
    for i in range(7):
        for b in (False, True):
            child = census.restrict(t, i, b, 7)
            if len(census.active(child, 6)) != 6 or orb.canon(child, 6) != key:
                continue
            chain = [dict(kind="restriction", table=t, n=7, i=i, b=b, child=child),
                     dict(kind="source", table=child, n=6, fact=f)]
            try:
                expected_meta, expected, _ = emit7.build(
                    mirror, base, dict(q, lower=k, chain=chain))
            except (ValueError, validate.InvalidCandidate):
                continue
            if expected_meta == meta and expected == raw:
                return meta, info
    raise ValueError("not canonical pinned restriction bytes")

def audit_six(p, raw, mirror, base, meta, info, t):
    """A direct six-input permutation of one checked exact source only."""
    _, _, census, _ = engines()
    import emit
    src = raw.decode()
    k = info["value"]
    hits = list(re.finditer(SOURCE, src))
    if len(hits)!=1 or mirror is None or base is None:
        raise ValueError("ambiguous or unpinned six-input source")
    f = source_fact(mirror, base, hits[0], census)
    if f["lower"]!=k or len(census.active(t,6))!=6 or len(census.active(f["table"],6))!=6:
        raise ValueError("not a full-support exact six-input permutation")
    emit.general_permutation(t, f["table"], 6)
    w = witness(src, k)
    row = dict(gid=p["id"],table=t,lower=k,upper=k,
               chain=[dict(kind="source",table=t,n=6,fact=f)])
    expected_meta, expected, _ = emit.build(mirror,base,row,p,certificate=w)
    if expected!=raw or any(expected_meta[key]!=meta[key] for key in meta):
        raise ValueError("not canonical six-input permutation bytes")
    return meta,info
