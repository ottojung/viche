"""Read-only evidence of prior publication, independent of lease resets.

Closed PRs are not silently reopened or replaced. A past publication is
not a proof of invalidity, but identical bytes are not a new correction.
"""
import hashlib
import json
import re

from . import state

HEX=re.compile(r"[0-9a-f]{64}")
SHA=re.compile(r"[0-9a-f]{40}")


def published(gid):
    """Exact, recorded publication identities; ignore malformed log rows."""
    out=[]
    try:
        with open(state.events_path(gid),encoding="utf-8") as f:
            for line in f:
                try:
                    row=json.loads(line)
                    d=row.get("detail") or {}
                    if (row.get("kind")=="published" and type(d.get("pr")) is int
                            and d["pr"]>0 and SHA.fullmatch(d.get("sha") or "")
                            and HEX.fullmatch(d.get("digest") or "")):
                        out.append({k:d[k] for k in ("pr","sha","digest")})
                except (ValueError,TypeError,AttributeError):
                    continue
    except FileNotFoundError:
        pass
    return out


def replayed(rec,data):
    """Only fresh cycles: an ordinary same-PR correction is handled elsewhere."""
    if rec.get("pr_number") or rec.get("pending_pr_number"):
        return False
    digest=hashlib.sha256(data).hexdigest()
    return any(p["digest"]==digest for p in published(rec["gap_id"]))
