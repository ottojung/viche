"""Nonfatal, idempotent reconciliation after interruption or restart.

Queries remote ground truth (desk, fork, upstream PRs) before retrying.
Never opens a PR itself and never mistakes a checker verdict for novelty.
"""
import os
import re
import time

from . import config, desk as desk_mod, gitctl, github, state, frontier, lease_clock

VERDICT = re.compile(
    r"^Checked on the base repository at commit `([0-9a-f]{9,40})`\.\s+"
    r"\*\*(ACCEPTED|REJECTED|FAULT|REFUSED) \([^\n]*\)\*\*", re.M)


def current_verdict(comments, sha, resolve_repo=None):
    if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{40}", sha):
        return None
    resolve_repo = resolve_repo or github.repository_id
    verdicts = []
    for comment in comments:
        legacy = comment.get("author_id") == config.CHECKER_ID
        intake = (comment.get("author_id") == config.CHECKER_INTAKE_BOT_ID
                  and comment.get("app_id") == config.CHECKER_INTAKE_APP_ID)
        if not (legacy or intake):
            continue
        body = comment.get("body") or ""
        match = VERDICT.search(body)
        link = re.search(r"^Run: https://github\.com/([A-Za-z0-9-]+/[A-Za-z0-9_.-]+)/actions/runs/[0-9]+$", body, re.M)
        if (match and sha.startswith(match[1]) and link and
                resolve_repo(link[1]) == config.UPSTREAM_ID):
            verdicts.append((comment.get("created_at", ""), match[2]))
    return max(verdicts)[1] if verdicts else None


def _heartbeat(gap_id, rec, desk, force=False):
    if not rec.get("lease") or rec["state"] not in (
            "LEASED", "RESEARCHING", "CANDIDATE_READY", "LOCAL_CHECKED"):
        return
    now = time.time()
    if not force and not lease_clock.due(rec, now):
        return
    try:
        status = desk.beat(rec["lease"])
    except Exception:
        return
    if status == 410:
        state.stale_lease(gap_id, rec["lease"], "lease returned 410")
    elif status == 200:
        state.record_lease_renewal(gap_id, rec["lease"],
                                   getattr(desk, "last_expires_at", None), now)


def recover_fault(gap_id, rec, desk, gh, git=None):
    """Recover only an existing, fully validated PR; never create one here."""
    if rec["state"] != "FAULT" or not rec.get("commit_sha"):
        return False
    from . import jobs, publish
    git = git or gitctl
    fd = jobs.claim(gap_id)
    if fd is None:
        return False
    try:
        rec = state.load(gap_id)
        if rec["state"] != "FAULT" or not rec.get("commit_sha"):
            return False
        number = rec.get("pr_number") or rec.get("pending_pr_number") or gh.pr_exists_for(
            rec.get("branch") or config.branch_for(gap_id), gap_id)
        if not number:
            return False
        number = int(number)
        sha = rec["commit_sha"]
        pr, problems = gh.validate_created(number, sha, rec["path"],
                                           expected_commits=rec.get("expected_commits") or [sha])
        if problems:
            # The prior successful push/PR event plus a verified closed,
            # unmerged PR establishes that this stale signed attempt cannot
            # be recovered by adopting that PR. Leave the original branch
            # untouched. Once its lease has expired, retire only the local
            # attempt; no desk release or GitHub mutation.
            from . import publication_history
            history=publication_history.published(gap_id)
            expiry=rec.get("lease_expires_at")
            past=next((h for h in reversed(history) if h["pr"]==number
                       and h["sha"]==pr.get("head_sha")
                       and h["sha"]!=sha
                       and h["digest"]==rec.get("candidate_digest")),None)
            if (past and not rec.get("pr_number") and type(expiry) in (float,int) and expiry<=time.time()
                    and pr.get("state")=="closed" and pr.get("merged") is False
                    and pr.get("author_id")==config.CONTRIBUTOR_ID
                    and pr.get("head_repo_id")==config.FORK_ID
                    and pr.get("base_repo_id")==config.UPSTREAM_ID
                    and pr.get("base_ref")==config.BASE_REF
                    and pr.get("head_ref")==rec.get("branch")
                    and pr.get("title")==gap_id
                    and git.remote_branch_sha(rec["branch"])==past["sha"]):
                # No concurrent publisher owns the lock. Recheck state under
                # the state lock, and retain both the historic and new SHA.
                with state.lock(gap_id):
                    current=state.load(gap_id)
                    if (current["state"]=="FAULT" and current.get("commit_sha")==sha
                            and current.get("lease")==rec.get("lease")):
                        current.update(state="RELEASED",queued_lease=None,
                            pending_pr_number=None,intent=None,
                            failure_reason="expired duplicate of closed historical PR",
                            retired_publication=past)
                        state.save(current)
                        state.event(gap_id,"retired_publication",past)
                        return True
            state.update(gap_id, pending_pr_number=number,
                         failure_reason="PR recovery validation failed: " + "; ".join(problems))
            return False
        publish.record_pr(gap_id, rec, number, pr, desk)
        return True
    finally:
        os.close(fd)


def recover_pushed_fault(gap_id, rec, git):
    """Return a FAULT with a landed signed commit to the publisher.

    A fork push can time out after the commit was accepted remotely.  The
    publisher already recorded the exact signed commit and preserved the
    candidate bytes, but the FAULT state is otherwise terminal (reconcile's
    recover_fault only adopts an already existing PR, and the state machine
    forbids re-leasing or re-signing).  When the signed commit is confirmed on
    the fork and no PR exists yet, move the record back to SIGNED so the
    ordinary detached publisher resumes from that commit and opens the one PR.
    Never rebuild, re-sign or push here; that remains the publisher's job.
    """
    if rec["state"] != "FAULT" or not rec.get("commit_sha"):
        return False
    if rec.get("pr_number") or rec.get("pending_pr_number"):
        return False
    # Opening a PR requires a live desk beat; a resume on an ended lease just
    # bounces back to FAULT every cycle.  A FAULT cannot be re-leased either,
    # so leave an expired one settled in state instead of looping forever.
    exp = rec.get("lease_expires_at")
    if type(exp) not in (int, float) or exp <= time.time():
        return False
    from . import jobs
    if not os.path.isfile(jobs.candidate_path(gap_id)):
        return False
    branch = rec.get("branch") or config.branch_for(gap_id)
    try:
        remote = git.remote_branch_sha(branch)
    except Exception:
        return False
    if remote != rec["commit_sha"]:
        return False
    state.transition(gap_id, "SIGNED",
                     failure_reason="recovered FAULT: signed commit present on fork",
                     intent=None)
    return True


def reconcile_gap(gap_id, desk=None, gh=None, git=None, observed=None):
    """Return a short summary; never raise for one bad gap."""
    desk = desk or desk_mod.Desk()
    gh = gh or github
    git = git or gitctl
    rec = state.load(gap_id)
    if rec is None:
        return {"gap": gap_id, "result": "no-state"}
    if rec.get("release_pending"):
        from . import publish
        publish.release_submitted(gap_id, desk)
        rec = state.load(gap_id)
    if rec["state"] in ("ACCEPTED", "RELEASED", "STALE"):
        return {"gap": gap_id, "result": "terminal", "state": rec["state"]}

    if rec["state"] == "FAULT":
        if not recover_fault(gap_id, rec, desk, gh, git):
            if not recover_pushed_fault(gap_id, rec, git):
                return {"gap": gap_id, "result": "unresolved-fault", "state": "FAULT"}
        rec = state.load(gap_id)

    # Missing from a complete fresh frontier is a reason to confirm, not a verdict.
    _heartbeat(gap_id, rec, desk, force=frontier.missing(observed or {}, gap_id))
    rec = state.load(gap_id)
    if rec["state"] in ("ACCEPTED", "RELEASED", "STALE"):
        return {"gap": gap_id, "result": "terminal", "state": rec["state"]}

    # A detached deterministic publisher owns a durable candidate. Recovery
    # never starts a competing build or holds the short reconciliation pass.
    from . import jobs
    if rec["state"] != "PR_OPEN" and jobs.resume(gap_id):
        return {"gap": gap_id, "result": "publishing", "state": rec["state"]}

    branch = rec.get("branch") or config.branch_for(gap_id)
    remote = (git.remote_branch_sha(branch)
              if rec["state"] in ("SIGNED", "PUSHED", "PR_OPEN")
              else None)
    if remote and rec["state"] == "SIGNED":
        if remote == rec.get("commit_sha"):
            state.transition(gap_id, "PUSHED")
        else:
            state.transition(gap_id, "FAULT",
                             failure_reason="remote branch SHA differs")
    elif not remote and rec["state"] == "PUSHED":
        # Branch disappeared: do not silently re-push; record for inspection.
        state.update(gap_id, failure_reason="pushed branch missing at fork")

    number = rec.get("pr_number") or rec.get("pending_pr_number")
    if not number and rec["state"] in ("SIGNED", "PUSHED", "PR_OPEN"):
        number = gh.pr_exists_for(branch, gap_id)
    if not number and rec["state"] in ("SIGNED", "PUSHED"):
        # A process can die after push and before gh pr create.  Do not
        # strand a signed contribution indefinitely: finish idempotently
        # from its preserved proof file and pinned commit.
        candidate = os.path.join(rec.get("worktree") or "",
                                 rec.get("path") or "")
        if not rec.get("worktree"):
            # Fast publication (gitctl.fast_signed_commit) has no checkout; the publisher's own
            # validated copy of the exact bytes is kept beside the state record.
            from . import jobs
            candidate = jobs.candidate_path(gap_id)
        if os.path.isfile(candidate):
            try:
                from . import publish
                published = publish.publish(
                    gap_id, candidate, desk=desk, git=git, gh=gh)
                state.update(gap_id, last_reconcile=time.strftime(
                    "%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
                return {"gap": gap_id, "result": "publish-recovered",
                        "state": "PR_OPEN", "pr": published["pr"]}
            except Exception as e:
                state.update(gap_id, failure_reason=(
                    "retry PR publication after push: %s" % e))
        else:
            state.update(gap_id, failure_reason=(
                "signed publication recovery requires the preserved candidate"))
    if number:
        number = int(number)
        pr = gh.get_pr(number)
        # Revalidate the durable PR reference on every reconciliation. A gap
        # may have many competing submissions; neither title nor a matching
        # SHA alone identifies our contribution.
        if (pr.get("author_id") != config.CONTRIBUTOR_ID
                or pr.get("head_repo_id") != config.FORK_ID
                or pr.get("base_repo_id") != config.UPSTREAM_ID
                or pr.get("base_ref") != config.BASE_REF
                or pr.get("head_ref") != branch
                or pr.get("title") != gap_id):
            state.update(gap_id, failure_reason="reconcile: PR identity mismatch")
            return {"gap": gap_id, "result": "invalid-pr", "state": rec["state"]}
        if rec["state"] in ("PUSHED", "SIGNED", "LOCAL_CHECKED") and pr.get("head_sha") == rec.get("commit_sha"):
            validated, problems = gh.validate_created(number, rec["commit_sha"], rec["path"],
                expected_commits=rec.get("expected_commits") or [rec["commit_sha"]])
            if problems:
                state.update(gap_id, pending_pr_number=number,
                             failure_reason="PR recovery validation failed: " + "; ".join(problems))
                return {"gap": gap_id, "result": "invalid-pr", "state": rec["state"]}
            from . import publish
            publish.record_pr(gap_id, rec, number, validated, desk)
        if rec["state"] in ("PUSHED", "SIGNED", "LOCAL_CHECKED") and pr.get("head_sha") != rec.get("commit_sha"):
            state.update(gap_id, pending_pr_number=number, failure_reason="PR recovery head mismatch")
            return {"gap": gap_id, "result": "invalid-pr", "state": rec["state"]}
        if rec.get("pr_number") != number or rec.get("pr_url") != pr.get("url"):
            state.update(gap_id, pr_number=number, pr_url=pr.get("url"))
        current = state.load(gap_id)
        if current["state"] in ("PR_OPEN", "REJECTED") and not current.get("queued_lease") and pr.get("head_sha") == current.get("commit_sha"):
            verdict = current_verdict(gh.pr_comments(number), current.get("commit_sha"), gh.repository_id)
            # A checker success is not a merged contribution; a competitor
            # can win before the merge. Never apply an old revision's verdict.
            with state.lock(gap_id):
                latest = state.load(gap_id)
                if latest["state"] in ("PR_OPEN", "REJECTED") and not latest.get("queued_lease") and latest.get("commit_sha") == current.get("commit_sha"):
                    before = latest["state"]
                    previous_verdict = latest.get("external_verdict")
                    if pr.get("merged") is True and verdict in (None, "ACCEPTED"):
                        # A merge of our own identity-validated PR is definitive:
                        # the desk credits the step at merge. The checker does not
                        # always post a parseable ACCEPTED comment (batch merges),
                        # and requiring one stranded merged, credited contributions
                        # in PR_OPEN forever (e.g. L-meta-10167). A checker success
                        # without a merge is still handled below and stays nonterminal.
                        latest.update(state="ACCEPTED", external_verdict="ACCEPTED", queued_lease=None)
                        from . import ledger
                        ledger.mark("verdict", gap_id, verdict="ACCEPTED", sha=latest.get("commit_sha"), pr=number)
                    elif pr.get("state") == "closed" and not pr.get("merged"):
                        latest.update(state="STALE", failure_reason="PR closed without merge", queued_lease=None)
                    elif verdict in ("REJECTED", "REFUSED"):
                        latest.update(state="REJECTED", external_verdict=verdict, queued_lease=None)
                        if before != "REJECTED" or previous_verdict != verdict:
                            from . import ledger
                            ledger.mark("verdict", gap_id, verdict=verdict, sha=latest.get("commit_sha"), pr=number)
                    elif verdict == "FAULT":
                        latest.update(external_verdict="FAULT")
                    elif verdict == "ACCEPTED":
                        latest.update(external_verdict="ACCEPTED")
                    if latest["state"] != before or latest.get("external_verdict") != previous_verdict:
                        state.save(latest)
                    if latest["state"] != before:
                        state.event(gap_id, "state", {"to": latest["state"], "sha": latest.get("commit_sha")})
            from . import jobs
            jobs.resume_postcheck(gap_id, state.load(gap_id))
    rec = state.load(gap_id)
    state.update(gap_id, last_reconcile=time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                      time.gmtime()))
    return {"gap": gap_id, "result": "ok", "state": rec["state"],
            "pr": rec.get("pr_number")}


def reconcile_all(desk=None, gh=None, git=None):
    results = []
    observed = frontier.load()
    desk = desk or desk_mod.Desk()
    for gap_id in state.all_gaps():
        try:
            results.append(reconcile_gap(gap_id, desk=desk, gh=gh, git=git, observed=observed))
        except Exception as e:                       # nonfatal by construction
            try:
                rec = state.load(gap_id)
                if rec:
                    # Network or checker outages must not expire unrelated
                    # running research: preserve current state and retry.
                    state.update(gap_id, failure_reason="reconcile: %s" % e)
            except Exception:
                pass
            results.append({"gap": gap_id, "result": "error", "detail": str(e)})
    return results
