import json,os,stat
from pathlib import Path
from collections import Counter
from missions.pnp import state,assignment,retention,gitctl
r=Path(gitctl.MIRROR)/'worktrees';rows=[];counts=Counter()
for d in r.iterdir():
 try:
  sz=(d/'index').stat().st_blocks*512
  p=Path((d/'gitdir').read_text().strip()).parent
  a=assignment.workspace(p)
  if not a or not retention.terminal(state.load(a[0])) or not p.is_dir() or not assignment.binding(p):continue
  if (d/'info/sparse-checkout').read_text().splitlines()!=['/*','!/lean/PEqualNP/Outside/']:continue
  out=p/'lean/PEqualNP/Outside'
  # Only empty/missing Outside directories; never delete any local research.
  if out.is_symlink() or (out.exists() and not out.is_dir()):k='outside-unusual'
  elif out.is_dir() and any(out.iterdir()):k='outside-content'
  else:k='empty-outside'
  counts[k]+=1
  rows.append(dict(index=str(d/'index'),path=str(p),gap=a[0],size=sz,kind=k))
 except (OSError,ValueError):continue
rows.sort(key=lambda r:-r['size'])
print(counts)
for k in counts:print(k,sum(r['size'] for r in rows if r['kind']==k))
Path('index-census.json').write_text(json.dumps(rows,indent=2)+'\n')
print('top empty',[(r['gap'],r['size'],r['path']) for r in rows if r['kind']=='empty-outside'][:4])
