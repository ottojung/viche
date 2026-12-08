#!/bin/sh
set -eu
state=${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}/left-to-solve
python3 - "$state" <<'PY'
import json, os, sys
from pathlib import Path
root=Path(sys.argv[1])
checkout=root/"open-math-agents"
out={"mission":"left-to-solve","standing":True,
     "checkout_present":(checkout/"tools/oma.sh").is_file(),
     "setup_log_present":(root/"setup.log").is_file(),
     "workspace":str(root),"upstream_credit":"unmeasured"}
if (root/"status.json").is_file():
    try: out["worker_report"]=json.loads((root/"status.json").read_text())
    except (ValueError,OSError): out["worker_report"]="unreadable"
print(json.dumps(out))
PY
