#!/usr/bin/env python3
"""Tell the Founder when no model works, without needing a model.

Observation only: this never stops, starts or steers anything. It reads the
Antonina agent logs. If agents kept trying to run during the last window
(default 30 min) and none produced any model output, the town is stalled:
open one board issue for the Founder. When output resumes, comment the
duration and close it. Every outage is appended to outages.jsonl, the
availability record the Ministry of Economy uses for provider research.
"""
import json
import os
import subprocess
import sys
import time

OUTPUT_TYPES = {"text", "tool_use", "reasoning"}
ATTEMPT_TYPES = {"step_start", "error"}
TAIL_BYTES = 256 * 1024


def env(name, default):
    return os.environ.get(name) or default


def scan(agents_dir, now, window):
    """Return attempts, outputs, agents trying and the commonest errors."""
    attempts = outputs = 0
    trying = set()
    errors = {}
    try:
        names = os.listdir(agents_dir)
    except OSError:
        return None
    for name in names:
        log = os.path.join(agents_dir, name, "output.log")
        try:
            st = os.stat(log)
        except OSError:
            continue
        if now - st.st_mtime > window:
            continue
        with open(log, "rb") as f:
            f.seek(max(0, st.st_size - TAIL_BYTES))
            data = f.read().decode("utf-8", "replace")
        for line in data.splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if not isinstance(event, dict):
                continue
            ts = event.get("timestamp")
            if not isinstance(ts, (int, float)) or now - ts / 1000.0 > window:
                continue
            kind = event.get("type")
            if kind in OUTPUT_TYPES:
                outputs += 1
            elif kind in ATTEMPT_TYPES:
                attempts += 1
                trying.add(name)
                if kind == "error":
                    err = event.get("error") or {}
                    msg = str(err.get("message") or err.get("type") or "unknown")[:160]
                    errors[msg] = errors.get(msg, 0) + 1
    common = sorted(errors.items(), key=lambda kv: -kv[1])[:5]
    return {"attempts": attempts, "outputs": outputs,
            "agents": len(trying), "errors": common}


def utc(t):
    return time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(t))


def board(*args):
    r = subprocess.run(["antonina", "board"] + list(args),
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[:300])
    return r.stdout


def save(path, state):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, path)


def main():
    now = float(env("VICHE_MODEL_WATCH_NOW", str(time.time())))
    window = float(env("VICHE_MODEL_WATCH_WINDOW", "1800"))
    agents_dir = env("ANTONINA_AGENTS_DIR", os.path.expanduser(
        "~/.local/state/antonina/agents"))
    root = os.path.join(env("VICHE_STATE_ROOT", "/var/lib/lubko/wd/viche-state"),
                        "model-watch")
    os.makedirs(root, exist_ok=True)
    state_file = os.path.join(root, "state.json")
    try:
        state = json.load(open(state_file))
    except (OSError, ValueError):
        state = {"status": "up"}

    seen = scan(agents_dir, now, window)
    if seen is None:
        print("model-watch: Antonina agents directory unreadable: " + agents_dir,
              file=sys.stderr)
        return 1
    if seen["outputs"] > 0:
        observed = "up"
    elif seen["attempts"] >= 3:
        observed = "down"
    else:
        observed = state.get("status", "up")  # idle town: no evidence either way
    print("model-watch: %s attempts=%d outputs=%d agents=%d" % (
        observed, seen["attempts"], seen["outputs"], seen["agents"]), file=sys.stderr)

    if observed == "down":
        if state.get("status") != "down":
            state = {"status": "down", "since": now - window, "evidence": seen}
        if not state.get("issue"):
            errs = "\n".join("- %d x %s" % (n, m) for m, n in seen["errors"]) or "- (none logged)"
            body = (
                "No AI model has answered any Viche agent since at least %s. In the last %d "
                "minutes %d agents made %d attempts and got no model output at all, so every "
                "office is stalled and the town cannot repair this itself.\n\n"
                "Most common errors:\n%s\n\n"
                "Posted automatically by government/model-outage-watch.py, which needs no "
                "model. It comments and closes this issue when models work again. "
                "Outages are recorded in model-watch/outages.jsonl under the state root."
                % (utc(state["since"]), window // 60, seen["agents"],
                   seen["attempts"], errs))
            try:
                out = board("create", "--json", "--title",
                            "Viche: no working AI models (detected %s), the town is stalled"
                            % utc(now), "--body", body)
                made = json.loads(out)
                state["issue"] = made.get("id") or made.get("number")
            except (RuntimeError, ValueError, subprocess.TimeoutExpired) as e:
                print("model-watch: could not open the Founder issue, retrying next run: %s"
                      % e, file=sys.stderr)
        save(state_file, state)
        return 0

    if observed == "up" and state.get("status") == "down":
        minutes = int((now - state["since"]) // 60)
        record = {"since": state["since"], "until": now, "minutes": minutes,
                  "evidence": state.get("evidence"), "issue": state.get("issue")}
        with open(os.path.join(root, "outages.jsonl"), "a") as f:
            f.write(json.dumps(record) + "\n")
        issue = state.get("issue")
        if issue:
            try:
                board("comment", "--id", issue, "--author", "Viche model watch", "--body",
                      "Models are working again as of %s. The outage lasted about %d h %d min."
                      % (utc(now), minutes // 60, minutes % 60))
                board("close", "--id", issue)
            except (RuntimeError, subprocess.TimeoutExpired) as e:
                print("model-watch: could not close %s, retrying next run: %s"
                      % (issue, e), file=sys.stderr)
                save(state_file, state)
                return 0
        state = {"status": "up", "since": now}
    elif observed == "up":
        state.setdefault("since", now)
        state["status"] = "up"
    save(state_file, state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
