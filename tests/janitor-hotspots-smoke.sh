#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 - <<'PY'
import importlib.util,pathlib,tempfile
from unittest.mock import patch
spec=importlib.util.spec_from_file_location("hotspots","government/janitor-hotspots.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
with tempfile.TemporaryDirectory() as d:
 s=pathlib.Path(d)
 root=s/"pnp/cache/fork.git/objects/pack";root.mkdir(parents=True)
 p=root/("pack-"+"a"*40+".pack");p.write_bytes(b"x"*65536)
 for i in range(8):
  (root/("pack-"+str(i).zfill(40)+".keep")).write_text("fetch-pack 1 on fixture\n")
 row=m.observe(s,1000)
 assert row["mirror"]["pack_count"]==1
 assert row["mirror"]["fetch_keep_count"]==8
 assert row["alerts"]
 with patch.object(m,"measure",return_value={**row,"at":1120,"available_bytes":row["available_bytes"]-2*m.GIB,"alerts":[]}):
  later=m.observe(s,1120)
 assert later["available_delta_bytes"]==-2*m.GIB
 assert later["alerts"]
 assert m.observe(s,1130)==later
 print("Janitor producer hotspots: pack counts, recent-loss signal and sampling bound passed")
PY
