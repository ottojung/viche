"""Replay incidence map, automorphism generators, and independent C census."""
import json,subprocess
from pathlib import Path
d=json.loads(Path('orbits.json').read_text());v=d['coordinates'];n=len(v)
def dot(a,b):return sum(x*y for x,y in zip(a,b))%5
lines=[sum(1<<j for j,b in enumerate(v) if not dot(a,b)) for a in v]
assert sorted(d['rowmap'])==sorted(d['colmap'])==list(range(n))
assert all((d['rows'][i]>>j&1)==(not dot(v[d['rowmap'][i]],v[d['colmap'][j]])) for i in range(n) for j in range(n))
for p in d['generators']:
 assert sorted(p)==list(range(n))
 assert {sum(1<<p[j] for j in range(n) if l>>j&1) for l in lines}==set(lines)
parts=lines+sum(d['generators'],[])+[d['triangle'],len(d['reps'])]
for r in d['reps']:
 parts += [r['a'],r['b'],r['orbit'],r['anchored']]
subprocess.run(['cc','-O2','-Wall','-Wextra','-Werror','orbit_replay.c','-o','/tmp/viche-orbit-replay-dec4'],check=True)
subprocess.run(['/tmp/viche-orbit-replay-dec4'],input=' '.join(map(str,parts)),text=True,check=True)
