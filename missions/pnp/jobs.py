"""Durable one-command publication, independent of agent/tool timeouts."""
import fcntl
import os
import subprocess
import sys
import time

from . import attribution, config, publish, state, support, validate

READY = ("CANDIDATE_READY", "LOCAL_CHECKED", "SIGNED", "PUSHED", "REJECTED")


def candidate_path(gap):
    return os.path.join(state.gap_dir(gap), "candidate.lean")


def claim(gap):
    fd = os.open(os.path.join(state.gap_dir(gap), ".publisher.lock"),
                 os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return None
    return fd


def launch(gap, fd):
    """The child inherits the lock; death releases it, including SIGKILL."""
    log = os.path.join(state.gap_dir(gap), "publisher.log")
    with open(log, "ab") as out:
        subprocess.Popen([sys.executable, "-m", "missions.pnp.jobs", gap,
                          str(fd)], cwd=os.path.dirname(os.path.dirname(
                              os.path.dirname(os.path.abspath(__file__)))),
                         stdin=subprocess.DEVNULL, stdout=out, stderr=out,
                         pass_fds=(fd,), start_new_session=True)


def submit(gap, source, expected_lease=None, contributors=None,
           contributor_source=None, *, only_unclaimed=False):
    """Queue a candidate for publication.

    Contributors are optional and must be declared explicitly by trusted
    producer code with a source; they are never read from the candidate file.
    Automatic (only_unclaimed) submissions require an exact lease and are
    fenced at the local authorization boundary.
    """
    if only_unclaimed and not expected_lease:
        raise publish.StopPublish("exact lease required for automatic submission")
    rec = state.load(gap)
    if expected_lease and (not rec or rec.get("lease") != expected_lease):
        raise publish.StopPublish("assignment superseded")
    if not rec:
        raise publish.StopPublish("no acquired gap")
    fd = claim(gap)
    if fd is None:
        return {"gap": gap, "status": "publishing"}
    try:
        with open(source, "rb") as f:
            data = f.read(config.MAX_FILE_BYTES + 1)
        with state.lock(gap):
            rec = state.load(gap)
            if not rec or (expected_lease and rec.get("lease") != expected_lease):
                raise publish.StopPublish("assignment superseded")
            if only_unclaimed and os.path.exists(os.path.join(config.STATE_ROOT,"lbcert","STOP")):
                raise publish.StopPublish("automatic publication paused")
            if only_unclaimed and (rec["state"] not in ("LEASED","RESEARCHING")
                    or rec.get("candidate_digest") or rec.get("queued_lease")
                    or rec.get("pr_number") or rec.get("intent")):
                raise publish.StopPublish("another publication owns this assignment")
            if rec["state"] not in ("LEASED", "RESEARCHING", "PR_OPEN") + READY:
                raise publish.StopPublish("gap not publishable: " + rec["state"])
            if rec.get("value_packet"):
                from . import value
                if value.unbound(rec):
                    raise publish.StopPublish("bind the exact value before submission")
                if any(rec.get(k)!=v for k,v in value.concrete(rec["value_packet"],rec["value"]).items()):
                    raise publish.StopPublish("bound value metadata changed")
            meta = {"id": gap, "file": rec["path"], "module": rec["module"],
                    "statement": rec["statement"], "imports": rec["imports"]}
            digest = validate.validate(meta, data)
            from . import publication_history
            if publication_history.replayed(rec,data):
                raise publish.StopPublish("previously published identical bytes; fresh research required")
            if (not rec.get("pr_number") and not rec.get("pending_pr_number")
                    and publication_history.published(gap)):
                raise publish.StopPublish("historical PR: review closed-PR retry policy before resubmission")
            if rec["state"] in ("SIGNED", "PUSHED") and digest != rec["candidate_digest"]:
                raise publish.StopPublish("signed proof is immutable")
            before = rec["state"]
            if rec["state"] == "PR_OPEN":
                if (digest == rec.get("candidate_digest") or rec.get("local_check_status") != "failed"
                        or rec.get("external_verdict") == "ACCEPTED"):
                    return {"gap": gap, "pr": rec["pr_number"], "url": rec["pr_url"]}
                rec["state"] = "REJECTED"
            if (rec["state"] == "REJECTED" and digest == rec.get("candidate_digest")
                    and not rec.get("queued_lease")):
                raise publish.StopPublish("correction must change the proof")

            # Validate attribution before any candidate/state mutation. A bad
            # identity must not leave a queued candidate with stale attribution.
            prior_digest = rec.get("candidate_digest")
            same_attempt = (prior_digest == digest and
                            rec.get("queued_lease") == rec.get("lease"))
            declared = None
            source = None
            if contributors is not None:
                declared = list(contributors)
                source = contributor_source or "jobs.submit"
            elif os.environ.get("ANTONINA_AGENT_ID"):
                agent = os.environ["ANTONINA_AGENT_ID"]
                declared = ["Antonina Agent %s <%s@antonina.local>" %
                            (agent, agent)]
                source = "env:ANTONINA_AGENT_ID"
            if declared is not None:
                try:
                    idents = attribution.validated(declared)
                except attribution.AttributionError as exc:
                    raise publish.StopPublish(
                        "invalid co-author declaration: %s" % exc)
            else:
                idents = None

            # Reset attribution for a genuinely new candidate; preserve it only
            # when the exact digest and lease attempt match the queued one.
            if rec["state"] not in ("SIGNED", "PUSHED", "PR_OPEN", "ACCEPTED"):
                if idents is not None:
                    rec["coauthors"] = idents
                    rec["coauthor_source"] = source
                elif not same_attempt:
                    rec["coauthors"] = []
                    rec["coauthor_source"] = None
                state.event(gap, "coauthors_declared",
                            {"coauthors": rec.get("coauthors") or [],
                             "source": rec.get("coauthor_source"),
                             "digest": digest,
                             "attempt": support.attempt(rec)})

            state.atomic_write(candidate_path(gap), data.decode("utf-8"))
            if before in ("LEASED", "RESEARCHING", "CANDIDATE_READY"):
                rec.update(state="CANDIDATE_READY", candidate_digest=digest,
                           failure_reason=None)
            rec.update(queued_lease=rec["lease"], publisher_retry_at=None,
                       publisher_failures=0, publisher_memory_required=None)
            state.save(rec)
            if before != rec["state"]:
                state.event(gap, "state", {"to": rec["state"], "fields": {"candidate_digest": digest}})
            state.event(gap, "update", {"fields": {"queued_lease": rec["lease"]}})
        launch(gap, fd)
        return {"gap": gap, "status": "publishing", "digest": digest}
    finally:
        # Do not unlock explicitly: the child owns this open description.
        os.close(fd)


def resume(gap):
    rec = state.load(gap)
    if (not rec or rec["state"] not in READY or
            not rec.get("queued_lease") or rec["queued_lease"] != rec["lease"] or
            not os.path.isfile(candidate_path(gap))):
        return False
    if (rec.get("publisher_retry_at") or 0) > time.time():
        return True
    fd = claim(gap)
    if fd is None:
        return True
    try:
        launch(gap, fd)
        return True
    finally:
        os.close(fd)


def defer(gap, lease):
    """Bound retries without turning transient outages into failed proofs."""
    rec = state.load(gap)
    if (not rec or rec.get("lease") != lease or rec["state"] not in READY
            or rec.get("queued_lease") != lease):
        return
    attempts = min(8, (rec.get("publisher_failures") or 0) + 1)
    delay = min(900, 30 * 2 ** (attempts - 1))
    state.update(gap, publisher_failures=attempts,
                 publisher_retry_at=time.time() + delay)


def resume_postcheck(gap, rec):
    """Schedule verification only; do not sweep disposable worktrees here.

    All checkout creation and reclamation belongs to run_postcheck under the
    allocation lock. Reconciliation may overlap a live verifier.
    """
    from . import build_control, earlycheck, postcheck
    if (not postcheck.pending(rec) or earlycheck.inflight(rec)
            or (rec.get("local_check_retry_at") or 0) > time.time()):
        return
    if not build_control.resource_ready(rec):
        # The reconciler is the only caller of resume_postcheck in production.
        # Counting a resource deferral here is what actually opens the bounded
        # same-PR correction path under sustained memory/disk pressure; the
        # check itself is never launched, so postcheck.run cannot count it.
        postcheck.note_deferral(
            gap, rec, "local check deferred: host resource not ready",
            required=rec.get("publisher_memory_required"))
        return
    fd = claim(gap)
    if fd is not None:
        try:
            launch(gap, fd)
        finally:
            os.close(fd)


def run_postcheck(gap):
    from . import build_control, postcheck
    with build_control.postcheck_slot() as admitted:
        if admitted:
            postcheck.run(gap)


def run(gap, fd):
    lease = None
    try:
        os.environ["PNP_PUBLISH_LOCK_FD"] = str(fd)
        rec = state.load(gap)
        if rec["state"] == "PR_OPEN":
            run_postcheck(gap)
            return
        if rec["state"] not in READY or rec.get("queued_lease") != rec["lease"]:
            return
        os.environ["PNP_PUBLISH_GAP"] = gap
        lease = rec.get("lease")
        os.environ["PNP_PUBLISH_LEASE"] = lease or ""
        result = publish.publish(gap, candidate_path(gap))
        print(result, flush=True)
        run_postcheck(gap)
    except publish.StopPublish as exc:
        print("publication stopped:", exc, flush=True)
        if lease:
            defer(gap, lease)
    except Exception as exc:
        # Preserve the pending candidate for the ordinary recovery cycle.
        print("publication interrupted:", exc, flush=True)
        if lease:
            defer(gap, lease)
    finally:
        os.close(fd)


if __name__ == "__main__":
    run(sys.argv[1], int(sys.argv[2]))
