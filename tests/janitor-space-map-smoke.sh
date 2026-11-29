#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 - <<'PY'
import importlib.util,pathlib,tempfile,json
from unittest.mock import patch
spec=importlib.util.spec_from_file_location("space_map","government/janitor-space-map.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
with tempfile.TemporaryDirectory() as d:
 s=pathlib.Path(d);a=s/"a";b=s/"b";a.mkdir();b.mkdir()
 (a/"file").write_bytes(b"x"*8192)
 assert m.scan(a)["status"]=="complete"
 with patch.object(m,"roots",return_value=[a,b]):
  x=m.observe(s,100000);assert x["path"]==str(a) and x["status"]=="complete"
  with patch.object(m,"scan",return_value={"status":"timeout"}):
   x=m.observe(s,100181);assert x["path"]==str(b) and x["status"]=="timeout"
   x=m.observe(s,110000);assert x["path"]==str(a) and x["status"]=="timeout"
  r=json.loads((s/"janitor/space-map.json").read_text())
  assert r["roots"][str(a)]["last_complete"]["allocated_bytes"]>0
 print("Incremental space map: bounded cadence, rotation and preserved last complete sample passed")
PY
