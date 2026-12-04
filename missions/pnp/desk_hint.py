"""Bounded use of official desk recommendations after a null offer.

A recommendation is a level/kind filter, never a targeted acquisition or
proof-of claim. The global server retry still applies. Only one attempt
per recommendation; fresh positive status and exact selector identity
are required. No network or lease writes here.
"""
import json
import re
from pathlib import Path

from . import config, state, frontier

PATTERN = re.compile(
    r"No (?:open|solid|warmup|hard) step is free right now\. "
    r"The nearest free one is (L-[a-z0-9]+(?:-[a-z0-9]+)+), a "
    r"(warmup|solid|hard|open) (prove|refute|search|cut|value) step worth "
    r"(\d+) points?: ask with &level=(warmup|solid|hard|open)&kind=(prove|refute|search|cut|value), or without filters\.")
TTL_GRACE = 120


def path():
    return Path(config.STATE_ROOT)/"cache"/"desk-hint.json"


def parse(note, retry, now, requested_level=None, requested_kind=None):
    if not isinstance(note,str) or len(note)>512 or type(retry) not in (int,float) or not 0<retry<=900:
        return None
    m=PATTERN.fullmatch(note.strip())
    if not m:return None
    gid,level,kind,points,l2,k2=m.groups()
    if (level,kind)!=(l2,k2) or not config.GAP_ID_RE.fullmatch(gid):
        return None
    # Don't repeat the identical rejected selector as a recommendation.
    if level==requested_level and kind==requested_kind:return None
    if kind=="value" and level!="hard":return None
    return dict(gap=gid,level=level,kind=kind,points=int(points),at=now,
                not_before=now+retry,until=now+retry+TTL_GRACE)


def record(data,now,requested_level,requested_kind):
    row=parse(data.get("note"),data.get("retry_after_s"),now,requested_level,requested_kind)
    try:
        path().parent.mkdir(parents=True,exist_ok=True)
        state.atomic_write(str(path()),json.dumps(row or {})+"\n")
    except OSError:
        pass


def clear():
    try:path().unlink(missing_ok=True)
    except OSError:pass


# Matches posting.VALUE_LEASE_CAP: value leases are never rotated, so cap them.
VALUE_LEASE_CAP=2


def value_lane_open(held, values):
    """Do not serialize all value research behind one hard lease.

    A positive large wave can use an earned spare slot while earlier value
    research continues. A value still in posting (or unknown lane) must
    finish its short race first. The caller owns the capacity and pacing.
    """
    live=[r for r in held if r.get("value_packet")]
    if len(live)>=VALUE_LEASE_CAP:
        return False
    return not live or (type(values) is int and values>=10
                        and all(r.get("work_lane")=="research" for r in live))


def choose(mem,snapshot,now,held,batch):
    if batch:
        return None
    at=snapshot.get("observed")
    count=snapshot.get("offerable")
    if type(at) not in (int,float) or not 0<=now-at<=60 or type(count) is not int or count<=0:
        return None
    try:
        q=json.loads(path().read_text())
        if not q or not q["not_before"]<=now<=q["until"] or q["at"]<=mem.get("last_desk_hint",0):
            return None
        level,kind=q["level"],q["kind"]
        if level not in ("warmup","solid","hard","open") or kind not in ("prove","refute","search","cut","value"):
            return None
        # A desk recommendation is the server's own guidance after a declined
        # filtered request; not_before already honors retry_after_s and the
        # hint is one-shot. Do not block it with the self-imposed speculative
        # probe cooldowns, which can starve the recommended filter and cause
        # ~5-minute idle loops repeating the declined level/kind.
        if kind=="value" and (level!="hard" or
                not value_lane_open(held,frontier.positive_value_count(snapshot,now))):
            return None
        rows=snapshot["gaps"]
        if any(r.get("gap_id")==q["gap"] for r in held):return None
        row=rows.get(q["gap"])
        if row is None:
            # The recommendation is a non-targeted selector, not a claim on
            # the named unit. A partial listing can omit its hard value row;
            # the fresh desk aggregate must independently show a value offer.
            if (snapshot.get("complete") is not False or kind!="value"
                    or frontier.positive_value_count(snapshot,now) is None):
                return None
        else:
            if row.get("level")!=level or row.get("kind")!=kind:
                return None
            # An observed contradictory row still vetoes the recommendation.
            if (type(row.get("held")) is not int or type(row.get("parallel")) is not int
                    or row["held"]>=row["parallel"]):
                return None
        levels=snapshot.get("offerable_levels")
        if isinstance(levels,dict) and not levels.get(level):
            return None
        return q
    except (OSError,ValueError,KeyError,TypeError):
        return None


def consume(mem,hint,now):
    mem["last_desk_hint"]=hint["at"]
    if hint["level"] in ("hard","open"):
        mem["last_open_probe"]=now
    if hint["kind"]=="value":mem["last_value_probe"]=now
    # Persist consumption before a network call to avoid retry after restart.
    clear()
