#!/bin/sh
# A readable Town Hall page with an unreadable message timestamp is unknown,
# not evidence that the page contains no Founder request. Fail closed.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM

cat > "$d/check.py" <<'PY'
import importlib.util
import os
import time

path = os.environ["DIGEST_PATH"]
spec = importlib.util.spec_from_file_location("daily_digest", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

for bad_created_at in (None, "", "not-a-timestamp", "2026-99-99T99:99:99Z"):
    def fake_antonina_json(*args, bad=bad_created_at):
        return {
            "messages": [{
                "id": "material-ask",
                "createdAt": bad,
                "author": "economy",
                "body": "NEEDS-FOUNDER: a concrete Founder decision",
            }],
        }

    mod.antonina_json = fake_antonina_json
    try:
        mod.townhall_needs_messages(int(time.time()))
    except mod.Unavailable:
        pass
    else:
        raise AssertionError("invalid createdAt was silently treated as no request: %r" % (bad_created_at,))
PY

DIGEST_PATH="$repo/government/daily-digest.py" python3 "$d/check.py"
echo 'Daily digest invalid-timestamp smoke passed'
