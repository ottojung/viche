#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 - <<'PY'
import importlib.util,tempfile,pathlib,time,os,hashlib
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('archive','government/janitor-suite-archive.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
with tempfile.TemporaryDirectory() as d:
 s=pathlib.Path(d);(s/'branches').mkdir();(s/'janitor').mkdir()
 p=s/'branches/suite-compliance-123.json';raw=b'{"data":"'+b'x'*100000+b'"}'
 p.write_bytes(raw);os.utime(p,(time.time()-2*m.AGE,)*2)
 fresh=s/'branches/suite-compliance-124.json';fresh.write_bytes(raw)
 q=s/'branches/unique.json';q.write_bytes(raw);os.utime(q,(time.time()-2*m.AGE,)*2)
 with patch.object(m,'clear',return_value=False):
  assert m.archive(s)['removed']==0 and p.exists()
 with patch.object(m,'clear',return_value=True):
  dry=m.archive(s,dry=True)
  assert dry['scanned']==1 and dry['removed']==0 and p.exists()
  result=m.archive(s)
  assert result['removed']==1 and not p.exists() and result['net_allocated_bytes']>0
  assert m.read_detail(s,str(p),hashlib.sha256(raw).hexdigest())==raw
  assert fresh.exists() and q.exists()
  try:m.read_detail(s,str(p),'wrong')
  except FileNotFoundError:pass
  else:raise AssertionError('wrong hash accepted')
print('suite archive: age, allowlist, live refusal, dry-run, hash and recovery passed')
PY
