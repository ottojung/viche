#!/usr/bin/env python3
"""Stable operator interface for the PnP contribution workflow.

    python3 missions/pnp/cli.py status
    python3 missions/pnp/cli.py acquire [--hard]
    python3 missions/pnp/cli.py beat <gap-id>
    python3 missions/pnp/cli.py release <gap-id> <reason> --operator-override --attempt ATTEMPT --evidence EVIDENCE
    python3 missions/pnp/cli.py submit <gap-id> <candidate-file>
    python3 missions/pnp/cli.py reconcile
"""
import argparse
import contextlib
import fcntl
import json
import os
from pathlib import Path
import sys
import time

if __package__ in (None, ""):
    # Support the required direct invocation:
    #   python3 missions/pnp/cli.py <command>
    sys.path.insert(0, os.path.abspath(os.path.join(
        os.path.dirname(__file__), "..", "..")))
    from missions.pnp import (config, desk as desk_mod, publish,
                                reconcile, state, jobs, frontier, assignment, support, lease_clock)
else:
    from . import config, desk as desk_mod, publish, reconcile, state, jobs, frontier, assignment, support, lease_clock


def _printer(data):
    print(json.dumps(data, indent=2, sort_keys=True))


def cmd_status(args):
    d = desk_mod.Desk()
    desk_error = None
    try:
        docs = d.docs()
    except desk_mod.DeskError as e:
        docs = ""
        desk_error = str(e)
    try:
        desk_state = d.status()
    except desk_mod.DeskError as e:
        # The desk can be retired or unreachable.  Local state is still
        # useful, but the remote frontier is UNKNOWN, never zero.
        desk_state = {}
        desk_error = desk_error or str(e)
    # A gap directory can outlive its state file (for example an archived
    # test fixture leaves only lock files behind). Such a directory is not a
    # gap: skip it so the documented operator status command reports local
    # state instead of crashing on a None record.
    loaded = [(g, state.load(g)) for g in state.all_gaps()]
    loaded = [(g, rec) for g, rec in loaded if rec is not None]
    _printer({
        "headline": config.HEADER,
        "open_gaps": desk_state.get("open_gaps"),
        "held_now": desk_state.get("held_now"),
        "desk_error": desk_error,
        "docs_bytes": len(docs),
        "leases": [{"gap": g,
                    "state": rec["state"],
                    "expires": rec.get("lease_expires_at")}
                   for g, rec in loaded
                   if rec.get("lease")],
        "gaps": [{k: rec.get(k)
                  for k in ("gap_id", "state", "lease", "branch",
                            "commit_sha", "pr_number", "external_verdict")}
                 for g, rec in loaded],
    })


@contextlib.contextmanager
def acquisition_lock():
    os.makedirs(config.STATE_ROOT, exist_ok=True)
    fd = os.open(os.path.join(config.STATE_ROOT, "acquisition.lock"),
                 os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def held_records():
    # Signed/pushed candidates and unpublished faults still occupy a lease.
    # Submitted PRs do not; the remote desk independently enforces its cap.
    result = []
    for gid in state.all_gaps():
        rec = state.load(gid)
        if rec and rec.get("lease") and rec["state"] not in (
                "RELEASED", "STALE", "ACCEPTED", "PR_OPEN", "REJECTED"):
            if rec["state"] == "FAULT" and (rec.get("lease_expires_at") or 0) <= time.time():
                continue
            result.append(rec)
    return result


def cmd_acquire(args):
    # Manual maintenance is supported only when the allocator is absent.
    # Do not let a stale Executive instruction compete with the live broker.
    os.makedirs(config.STATE_ROOT, exist_ok=True)
    fd = os.open(os.path.join(config.STATE_ROOT, "allocator-loop.lock"),
                 os.O_CREAT | os.O_RDWR, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("allocator running; use status and staff research_focus", file=sys.stderr)
            return 2
        with acquisition_lock():
            return acquire(args, desk_mod.Desk())
    finally:
        os.close(fd)


def acquire(args, d, report=True):
    """Caller holds acquisition_lock; both CLI and daemon use this path."""
    d.docs()
    held = len(held_records())
    if held >= config.MAX_LEASES:
        print("refusing to exceed the desk's %d active leases" %
              config.MAX_LEASES, file=sys.stderr)
        return 2
    proof_of=getattr(args,"proof_of",None)
    if proof_of:
        from missions.pnp.lbcert import ready
        if not ready.verified(proof_of):
            return 2
    unit=getattr(args,"unit",None)
    answer = d._next_gap(hard=args.hard, another=args.another,
                         **({"unit":unit,"value_capable":bool(getattr(args,"value_capable",False))} if unit else {}),
                         **({"proof_of":proof_of} if proof_of else {}),
                         **({"level":args.level} if getattr(args,"level",None) else {}),
                         **({"kind":args.kind} if getattr(args,"kind",None) else {}))
    if answer is None:
        print("no claimable gap right now; retry later", file=sys.stderr)
        return 1
    gap, lease_data = answer["gap"], answer["lease"]
    acquired_at = time.time()
    clock_fields = lease_clock.fields(lease_clock.parse_expiry(lease_data), acquired_at)
    lease = lease_data.get("id") if isinstance(lease_data, dict) else lease_data
    raw_terms=lease_data.get("terms") if isinstance(lease_data,dict) else None
    terms={}
    if isinstance(raw_terms,dict):
        if type(raw_terms.get("points")) is int and raw_terms["points"]>=0:terms["points"]=raw_terms["points"]
        for k in ("level","kind"):
            if isinstance(raw_terms.get(k),str):terms[k]=raw_terms[k][:40]
        if type(raw_terms.get("race")) is bool:terms["race"]=raw_terms["race"]
    level = getattr(args,"level",None)
    lane = getattr(args,"work_lane",None)
    if terms.get("level") in ("hard","open") and not proof_of and not unit:
        lane = "research"
    hard = bool(args.hard or level in ("hard","open") or terms.get("level") in ("hard","open"))
    if not isinstance(lease, str) or not lease:
        print("desk returned a malformed lease", file=sys.stderr)
        return 2
    gid = gap.get("id")
    if not isinstance(gid, str) or not config.GAP_ID_RE.match(gid):
        print("desk returned a gap id failing the grammar", file=sys.stderr)
        return 2
    if unit and gid!=unit:
        print("exact-unit answer named another gap; not recording it",file=sys.stderr)
        return 2
    value_packet = None
    if gap.get("kind") == "value":
        from missions.pnp import value
        try:
            value_packet = value.packet(gap)
        except ValueError as exc:
            print("desk returned invalid value packet: "+str(exc),file=sys.stderr)
            return 2
        # A value step has no Lean module until a researcher binds k.
        gap = dict(gap, statement=value_packet["template"], module=None, file=None)
        from missions.pnp import value_fast
        if unit:
            from . import exact_target
            lane = "posting" if (value_fast.supports(value_packet)
                                  or exact_target.value_source(value_packet) is not None) else "research"
        else:
            lane = "posting" if value_fast.supports(value_packet) else "research"
    elif not all(isinstance(gap.get(k), str) and gap[k].strip()
                 for k in ("statement", "module", "file")):
        print("desk returned incomplete assignment metadata", file=sys.stderr)
        return 2
    from missions.pnp import brief
    desk_notes = brief.acquisition(gap, answer)
    prior = state.load(gid)
    if prior is not None:
        # The desk granted a fresh lease for a gap we have seen before.  The
        # old behaviour released it with reason 'other', which (per live
        # join.txt) re-arms a one-hour cooldown and feeds the ten-minute step
        # rate limit.  With several workers churning acquire/release this
        # locked the whole handle out of the desk.  Adopt the fresh lease so
        # the gap can actually be worked; the event log keeps every attempt.
        if prior["state"] in ("RELEASED", "STALE"):
            rec = state.reacquire(
                gid, statement=gap.get("statement"),
                module=gap.get("module"), path=gap.get("file"),
                value_packet=value_packet, value=None,
                imports=gap.get("imports") or [],
                gap_title=gap.get("title"),
                context=gap.get("context"), dead=gap.get("dead"), desk_notes=desk_notes,
                acquisition_hard=hard, acquisition_prs=gap.get("pr_open"), lease_terms=terms,
                acquisition_level=level, work_lane=lane,
                lease=lease, lease_obtained_at=acquired_at, **clock_fields)
            state.event(gid, "acquired", {"hard": hard,
                                          "another": bool(args.another),
                                          "reacquired": True, "lease_terms":terms})
            from . import ledger
            ledger.mark("leased", gid, proof_of=bool(proof_of), exact_unit=bool(unit), reacquired=True, lease_terms=terms, lane=lane, rival_prs=gap.get("pr_open"), requested_kind=getattr(args,"kind",None))
            if report:
                _printer({"gap": gid, "file": rec["path"],
                          "module": rec["module"], "lease": lease,
                          "reacquired": True, "headline": config.HEADER})
            return 0
        if prior.get("lease") == lease:
            # At capacity the desk may return an existing lease rather than
            # null. This is idempotent, not a spare lease or a new assignment.
            print("desk returned already recorded lease for " + gid, file=sys.stderr)
            return 1
        # Genuine duplicate: an active lease/PR already exists.  Never
        # release the spare lease with 'other'/'out_of_time': that triggers
        # the cooldown and rate limit.  Let the spare lease expire on its own.
        print("gap already has an active local lease; ignoring spare desk "
              "lease (it will expire) - never release it as 'other'",
              file=sys.stderr)
        return 1
    rec = state.create(gid, state="LEASED",
                       statement=gap.get("statement"),
                       module=gap.get("module"), path=gap.get("file"),
                       value_packet=value_packet, value=None,
                       imports=gap.get("imports") or [],
                       gap_title=gap.get("title"),
                       context=gap.get("context"), dead=gap.get("dead"), desk_notes=desk_notes,
                       acquisition_hard=hard, acquisition_prs=gap.get("pr_open"), lease_terms=terms,
                       acquisition_level=level, work_lane=lane,
                       lease=lease, lease_obtained_at=acquired_at, **clock_fields)
    state.event(gid, "acquired", {"hard": hard,
                                  "another": bool(args.another), "lease_terms":terms})
    from . import ledger
    ledger.mark("leased", gid, proof_of=bool(proof_of), exact_unit=bool(unit), lease_terms=terms, lane=lane, rival_prs=gap.get("pr_open"), requested_kind=getattr(args,"kind",None))
    if report:
        _printer({"gap": gid, "file": rec["path"], "module": rec["module"],
                  "lease": lease, "headline": config.HEADER})
    return 0


def cmd_beat(args):
    rec = state.load(args.gap)
    if not rec or not rec.get("lease"):
        print("no lease for gap", file=sys.stderr)
        return 2
    d = desk_mod.Desk()
    observed = time.time()
    status = d.beat(rec["lease"])
    if status == 410:
        state.stale_lease(args.gap, rec["lease"], "lease returned 410")
        print("lease is gone (410); stop work on this gap", file=sys.stderr)
        return 1
    if status != 200 or not state.record_lease_renewal(
            args.gap, rec["lease"], getattr(d, "last_expires_at", None), observed):
        print("lease renewal not recorded", file=sys.stderr)
        return 2
    print("lease renewed")
    return 0


def cmd_release(args):
    """Exceptional operator repair, never a competing portfolio mechanism."""
    if not args.operator_override or not args.attempt or not args.evidence or not args.evidence.strip():
        print("Routine release belongs to the lease evaluator: use portfolio release GAP ATTEMPT --reason ... --evidence ... . "
              "For deliberate operator repair use --operator-override --attempt ATTEMPT --evidence EVIDENCE.",file=sys.stderr)
        return 2
    if len(args.evidence)>4000 or args.reason not in config.RELEASE_REASONS-{"submitted"}:
        print("invalid operator release evidence/reason (submitted is publisher-only)",file=sys.stderr)
        return 2
    if not config.GAP_ID_RE.fullmatch(args.gap):
        print("invalid gap",file=sys.stderr);return 2
    rec=state.load(args.gap)
    if not support.active(rec) or support.attempt(rec)!=args.attempt:
        print("obsolete or nonresearch assignment; inspect the current attempt",file=sys.stderr);return 2
    fd=jobs.claim(args.gap)
    if fd is None:
        print("publisher owns assignment; release refused",file=sys.stderr);return 2
    try:
        with state.lock(args.gap):
            rec=state.load(args.gap)
            if (not support.active(rec) or support.attempt(rec)!=args.attempt
                    or rec.get("queued_lease") or rec.get("intent")
                    or rec.get("pr_number") or rec.get("candidate_digest")):
                print("assignment changed or publication pending; release refused",file=sys.stderr);return 2
            detail={"attempt":args.attempt,"reason":args.reason,"evidence":args.evidence.strip(),
                    "agent":os.environ.get("ANTONINA_AGENT_ID"),"pid":os.getpid(),"operator_override":True}
            # Durable evidence even if the network operation fails after dispatch.
            state.event(args.gap,"operator_release_requested",detail)
            try:
                desk_mod.Desk().release(rec["lease"],args.reason)
            except Exception as exc:
                state.event(args.gap,"operator_release_uncertain",{"attempt":args.attempt,"error_type":type(exc).__name__})
                print("release not confirmed; reconcile before retrying",file=sys.stderr);return 1
            rec.update(state="RELEASED",failure_reason=args.reason)
            state.save(rec)
            state.event(args.gap,"state",{"to":"RELEASED","fields":{"failure_reason":args.reason}})
            state.event(args.gap,"operator_release",detail)
        print("released "+args.gap+" with reason "+args.reason)
        return 0
    finally:
        os.close(fd)


def cmd_bind_value(args):
    from missions.pnp import value
    try:
        # Only an exact immutable workspace binding may choose k.
        bound = assignment.binding(Path.cwd())
        if not bound:
            raise ValueError("use your live bound value workspace")
        _printer(value.bind(bound[0],bound[1],args.k))
        return 0
    except (OSError,ValueError) as exc:
        print("VALUE BINDING REFUSED: "+str(exc),file=sys.stderr)
        return 1


def cmd_submit(args):
    try:
        expected = None
        for path in (Path.cwd(), Path(args.candidate).resolve().parent):
            if assignment.workspace(path):
                gap, lease = assignment.resolve(args.gap, cwd=path)
                if expected is not None and expected != lease:
                    raise ValueError("candidate belongs to a different assignment")
                expected = lease
        _printer(jobs.submit(args.gap, args.candidate, expected_lease=expected))
    except (publish.StopPublish, jobs.validate.InvalidCandidate, OSError, ValueError) as exc:
        print("PUBLISH STOPPED: " + str(exc), file=sys.stderr)
        return 1
    return 0


def cmd_reconcile(args):
    _printer(reconcile.reconcile_all())
    return 0


def cmd_guard(args):
    try:
        gap, lease = assignment.resolve(args.gap, args.lease)
        result = frontier.checkpoint(gap, lease)
        if result["decision"] == "continue":
            from missions.pnp import focus
            chosen = focus.current()
            rec = state.load(gap)
            if chosen and rec and focus.key(chosen) != (gap, lease) and rec["state"] in ("LEASED","RESEARCHING") and not assignment.general():
                result = {"decision":"wait","reason":"focus switched; preserve work and finish cooperatively",
                          "research_focus":chosen["gap_id"]}
        if result["decision"] == "continue":
            # Advisory only; an unavailable evidence channel must not stop work.
            try:
                rec = state.load(gap)
                if rec and rec.get("lease") == lease:
                    from missions.pnp import brief
                    packet = brief.read(rec)
                    if packet:
                        result["desk_notes"] = packet
                    advice = support.read(rec)
                    if advice:
                        result["research_advice"] = advice
                    findings = support.findings(rec)
                    if findings:
                        result["research_findings"] = findings
                    try:
                        from missions.pnp.research import knowledge
                        cumulative = knowledge.relevant(rec)
                        if cumulative:
                            result["cumulative_research"] = cumulative
                    except Exception:
                        pass

            except (OSError, ValueError, TypeError, KeyError):
                pass
    except (OSError, ValueError) as exc:
        result = {"decision": "wait", "reason": str(exc)}
    if result.get("decision") == "continue":
        try:
            from missions.pnp import tools, preflight
            # Keep the guard compact, with an explicit current discovery command.
            snap = tools.snapshot()
            result["research_tools"] = {"revision":snap["revision"],"command":snap["command"],
                "instruction":"Inspect current inventory when unfamiliar or revised; use relevant capabilities before redundant manual work."}
            rec = state.load(gap)
            if rec and rec.get("lease")==lease:
                generated = preflight.read(rec)
                if generated:
                    result["automatic_proof_preflight"] = generated
        except (OSError,ValueError,TypeError,KeyError):
            pass
    _printer(result)
    return 0


def cmd_assignment(args):
    try:
        _printer(assignment.prepare(args.gap, worker=getattr(args, "worker", None)))
        return 0
    except (OSError, ValueError, RuntimeError) as exc:
        print("assignment unavailable: " + str(exc), file=sys.stderr)
        return 1


def main(argv=None):
    parser = argparse.ArgumentParser(prog="pnp")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    acq = sub.add_parser("acquire")
    acq.add_argument("--hard", action="store_true")
    acq.add_argument("--another", action="store_true")
    acq.add_argument("--kind",choices=("prove","refute","search","cut","value"))
    acq.set_defaults(fn=cmd_acquire)
    beat = sub.add_parser("beat")
    beat.add_argument("gap")
    beat.set_defaults(fn=cmd_beat)
    rel = sub.add_parser("release")
    rel.add_argument("gap")
    rel.add_argument("reason")
    rel.add_argument("--operator-override",action="store_true",help="exceptional explicit operator repair only")
    rel.add_argument("--attempt",help="exact current attempt from portfolio inspect")
    rel.add_argument("--evidence",help="substantive reason for exceptional operator repair")
    rel.set_defaults(fn=cmd_release)
    val = sub.add_parser("bind-value")
    val.add_argument("k",type=int)
    val.set_defaults(fn=cmd_bind_value)
    subp = sub.add_parser("submit")
    subp.add_argument("gap")
    subp.add_argument("candidate")
    subp.set_defaults(fn=cmd_submit)
    guard = sub.add_parser("guard")
    guard.add_argument("gap", nargs="?")
    guard.add_argument("--lease")
    guard.set_defaults(fn=cmd_guard)
    bind = sub.add_parser("assignment")
    bind.add_argument("gap")
    bind.add_argument("--worker", help="distinct parallel research workspace label")
    bind.set_defaults(fn=cmd_assignment)
    sub.add_parser("reconcile").set_defaults(fn=cmd_reconcile)
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
