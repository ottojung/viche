#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 - <<'PY'
import importlib.util, io, os, pathlib, tempfile, time
from contextlib import redirect_stderr, redirect_stdout
spec = importlib.util.spec_from_file_location('recon', 'government/janitor-quarantine-reconcile.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def run(state, dry=False):
    out, err = io.StringIO(), io.StringIO()
    argv = ['--state', str(state)] + (['--dry-run'] if dry else [])
    with redirect_stdout(out), redirect_stderr(err):
        rc = m.main(argv)
    return rc, out.getvalue(), err.getvalue()

with tempfile.TemporaryDirectory() as d:
    state = pathlib.Path(d)
    quar = state/'quarantine'; ledger = state/'janitor/quarantined.tsv'
    (state/'branches').mkdir(); quar.mkdir(); (state/'janitor').mkdir()
    # manifest-backed directory
    a = quar/'aaa'; a.mkdir(); (a/'f.gz').write_bytes(b'x')
    (a/'MANIFEST.txt').write_text('at=2026-12-04T01:13:30Z\nsource=%s/branches\n' % state)
    # JSON manifest
    b = quar/'bbb'; b.mkdir(); (b/'f.gz').write_bytes(b'x')
    (b/'MANIFEST.json').write_text('{"at":"2026-12-04T01:27:30Z","source":"%s/branches"}' % state)
    # TSV manifest with at/source only in EVIDENCE.txt
    c = quar/'ccc'; c.mkdir(); (c/'f.gz').write_bytes(b'x')
    (c/'MANIFEST.txt').write_text('file\t1\t2\n')
    (c/'EVIDENCE.txt').write_text('at: 2026-12-04T01:51:20Z\nsource: %s/branches/s.json.gz\n' % state)
    # no manifest, source outside branches, future stamp
    (quar/'ddd').mkdir()
    e = quar/'eee'; e.mkdir(); (e/'MANIFEST.txt').write_text('at=2026-12-04T01:00:00Z\nsource=/etc\n')
    f = quar/'fff'; f.mkdir(); (f/'MANIFEST.txt').write_text('at=2099-01-01T00:00:00Z\nsource=%s/branches\n' % state)

    rc, out, err = run(state, dry=True)
    assert rc == 0 and len(out.strip().splitlines()) == 3 and not ledger.exists()
    assert 'manifest declares no source' in err and 'outside' in err and 'future' in err

    rc, out, err = run(state)
    assert rc == 0 and 'adopted 3 entries' in err
    rows = ledger.read_text().splitlines()
    assert rows[0] == 'ts\tsrc\tdest\tsize_kb\tquarantined_at' and len(rows) == 4
    assert all(len(r.split('\t')) == 5 for r in rows[1:])

    rc, out, err = run(state)
    assert rc == 0 and '0 entries' in err and len(ledger.read_text().splitlines()) == 4

    # A ledger without the exact header is refused rather than extended.
    ledger.write_text('garbage\n')
    rc, out, err = run(state)
    assert rc != 0

print('quarantine reconcile: manifests, validation, dry-run and idempotence passed')
PY
