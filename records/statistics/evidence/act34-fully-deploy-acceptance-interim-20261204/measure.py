#!/usr/bin/env python3
"""Deterministic, hermetic check of the frozen 2026-12-04T00:47:18Z evidence.

Reads ONLY files in its own directory. No live agent, board, Git, ledger,
provider or billing access. Every assertion is derived from frozen bytes.
"""
import hashlib
import json
import re
from pathlib import Path

D = Path(__file__).resolve().parent
DECISION_ID = "sha256:a7fZMZ-g6bPdsBbKu7PaxN1QginfTKa3ynAf-XZgtoQ"
EXEC_ID = "sha256:RhkTn__x94Ow5Zfu9IyhPQEdVepn2i8s9Ox0hEOH_Bk"
DECISION_AT = "2026-12-03T20:24:02.738Z"
EXEC_AT = "2026-12-04T00:42:41.823Z"
OFFICES = ("statistics", "foresight", "strategy", "spying")

checks = []


def check(name, ok, detail):
    checks.append({"name": name, "pass": bool(ok), "detail": detail})


def load(name):
    return json.loads((D / name).read_text(encoding="utf-8"))


def text(name):
    return (D / name).read_text(encoding="utf-8")


capture = text("CAPTURE_TIME.txt").strip()
board = load("board-issue.json")
msgs = board.get("messages") or []
decision = next((m for m in msgs if m.get("id") == DECISION_ID), None)
exec_msg = next((m for m in msgs if m.get("id") == EXEC_ID), None)

check("founder_decision_exact_author_and_id",
      decision is not None and decision.get("author") == "Vitalik"
      and "FULLY DEPLOY THE KNOWLEDGE OFFICES" in (decision.get("body") or ""),
      None if decision is None else {"author": decision["author"], "at": decision["createdAt"]})
check("founder_decision_timestamp", bool(decision) and decision.get("createdAt") == DECISION_AT,
      None if decision is None else decision.get("createdAt"))
check("executive_update_present_and_claims_four_live",
      exec_msg is not None and exec_msg.get("author") == "executive"
      and "Live knowledge-office agents" in (exec_msg.get("body") or "")
      and "Not yet landed; integration pending" in (exec_msg.get("body") or ""),
      None if exec_msg is None else {"author": exec_msg["author"], "at": exec_msg["createdAt"]})
check("executive_update_timestamp", bool(exec_msg) and exec_msg.get("createdAt") == EXEC_AT,
      None if exec_msg is None else exec_msg.get("createdAt"))

canon_head = text("canonical-head.txt").strip()
branch_head = text("executive-branch-head.txt").strip()
canon_ver = text("canonical-knowledge-activation-verify.sh")
prop_ver = text("proposed-knowledge-activation-verify.sh")
check("gate_disable_not_landed_on_canonical_main", canon_head != branch_head,
      {"canonical_head": canon_head, "executive_branch_head": branch_head})
check("canonical_verifier_bytes_still_gate",
      "Founder directive 2026-12-03" not in canon_ver
      and "knowledge-act34-gate.py" in canon_ver
      and "unverified Economy runtime control" not in canon_ver,
      {"canonical_has_disable_comment": "Founder directive 2026-12-03" in canon_ver,
       "canonical_references_act34_gate": "knowledge-act34-gate.py" in canon_ver})
check("proposed_verifier_has_early_allow_for_four",
      "Founder directive 2026-12-03" in prop_ver
      and "statistics|foresight|strategy|spying)" in prop_ver
      and re.search(r"statistics\|foresight\|strategy\|spying\)\s*\n\s*exit 0", prop_ver) is not None,
      {"proposed_contains_case": "statistics|foresight|strategy|spying)" in prop_ver})

for o in OFFICES:
    g = text("gate-%s.txt" % o)
    check("canonical_gate_refuses_%s" % o,
          g.rstrip().endswith("rc=1") and "HOLD: unverified Economy runtime control" in g,
          g.strip()[:160])
check("gate_negative_control_unknown_office_fails_closed",
      text("gate-negative-control.txt").rstrip().endswith("rc=1"),
      text("gate-negative-control.txt").strip()[:80])

integ = text("integrator-executive.txt")
line = next((l for l in integ.splitlines() if "act34-gate-disable-20261203" in l), "")
check("integrator_shows_delivery_under_review_not_landed",
      "under independent review" in line and "landed on main" not in line, line.strip())

statuses = {o: load("agent-status-%s.json" % o) for o in OFFICES}
check("statistics_agent_live", statuses["statistics"].get("state") == "running"
      and statuses["statistics"].get("alive") is True,
      {k: statuses["statistics"].get(k) for k in ("state", "alive", "model")})
check("foresight_agent_live", statuses["foresight"].get("state") == "running"
      and statuses["foresight"].get("alive") is True,
      {k: statuses["foresight"].get(k) for k in ("state", "alive", "model")})
check("strategy_agent_clearexit_not_live", statuses["strategy"].get("state") == "clearexit"
      and statuses["strategy"].get("alive") is False
      and statuses["strategy"].get("finished_at") is not None,
      {k: statuses["strategy"].get(k) for k in ("state", "alive", "finished_at")})
check("spying_agent_killed_signal9", statuses["spying"].get("state") == "killed"
      and statuses["spying"].get("alive") is False
      and statuses["spying"].get("exit_signal") == 9
      and statuses["spying"].get("native_session_id") is not None,
      {k: statuses["spying"].get(k) for k in ("state", "alive", "exit_signal", "finished_at", "native_session_id")})
check("spying_killed_after_executive_live_claim",
      statuses["spying"].get("finished_at", 0) > 1796344961,
      {"spying_finished_unix": statuses["spying"].get("finished_at"),
       "executive_post_unix": 1796344961})

agent_list = load("agent-list.json")
check("antonina_registry_readable", agent_list.get("unreadable") == [],
      {"unreadable": agent_list.get("unreadable")})
live_spying = [a for a in agent_list.get("agents", [])
               if "/branches/spying" in (a.get("cwd") or "") and a.get("state") == "running"]
check("no_live_replacement_spying_agent", live_spying == [],
      {"live_spying": [a.get("id") for a in live_spying]})
check("agent_status_negative_control_not_live",
      text("agent-status-negative-control.json").strip() == ""
      or load("agent-status-negative-control.json").get("state") != "running",
      "bogus id returned no running agent")

later = [m for m in msgs if m.get("createdAt", "") > EXEC_AT]
check("no_board_message_after_executive_update_at_capture", later == [],
      {"later_authors": [m.get("author") for m in later]})

canon_commits = text("canonical-commits-since-directive.txt").splitlines()
office_commits_on_main = [l for l in canon_commits
                          if re.search(r"(?i)\b(statistics|foresight|strategy|spying):", l)]
check("no_office_output_landed_on_main_in_window", office_commits_on_main == [],
      {"office_commits_on_main": office_commits_on_main})
all_branch = text("office-branch-commits.txt")
post_decision_branch = [l for l in all_branch.splitlines()
                        if re.match(r"^[0-9a-f]{40} 2026-12-", l)]
check("some_office_work_exists_only_on_unlanded_branches",
      len(post_decision_branch) >= 2
      and "Foresight:" in " ".join(post_decision_branch)
      and "Strategy:" in " ".join(post_decision_branch),
      post_decision_branch[:4])

cur = load("reservation-r1795595445-current.json")
old = load("reservation-r1795595445-preserved.json")
check("held_reservation_now_closed_on_live_ledger", cur.get("state") == "closed",
      {"current_state": cur.get("state"), "preserved_state": old.get("state")})
check("preserved_row_was_unbound_hold",
      old.get("state") == "held"
      and old.get("held_reason") == "meter_or_session_binding_unknown_after_launch"
      and old.get("native_session_id") is None,
      {"held_reason": old.get("held_reason"), "native_session_id": old.get("native_session_id")})
check("closure_usage_floored_at_ceiling",
      cur.get("usage", {}).get("tokens_total") == cur.get("caps", {}).get("tokens_total") == 11320103,
      {"usage_tokens": cur.get("usage", {}).get("tokens_total"),
       "caps_tokens": cur.get("caps", {}).get("tokens_total"),
       "charge_field": cur.get("charge")})
check("closure_usage_provenance_recorded",
      str(cur.get("usage", {}).get("source", "")).startswith("operator_capped_correction"),
      {"source": cur.get("usage", {}).get("source"),
       "closed_reason": cur.get("closed_reason"), "resolved_by": cur.get("resolved_by")})

passed = sum(1 for c in checks if c["pass"])
result = {
    "capture_utc": capture,
    "capture_unix": int(text("CAPTURE_UNIX.txt").strip()),
    "assertion_count": len(checks),
    "assertions_passed": passed,
    "all_assertions_pass": passed == len(checks),
    "checks": checks,
    "falsifiers": [
        "A canonical main head equal to the executive branch head, or canonical verifier bytes containing the 2026-12-03 Founder-directive early-exit block.",
        "Any of the four canonical gate checks returning rc=0 or no HOLD line.",
        "Integrator reporting the gate-disable delivery landed on main rather than under review.",
        "All four appointed agents live at capture (statistics, foresight, strategy and spying running/alive).",
        "A new board message from any office after the Executive's 00:42:41Z update by capture time.",
        "An office substantive commit landed on canonical main between the decision and capture.",
        "The named reservation still held, or a closure charge below its 11,320,103-token ceiling."
    ],
}
(D / "measurement.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"capture": capture, "all_pass": result["all_assertions_pass"],
                  "passed": passed, "count": len(checks)}, indent=2))
