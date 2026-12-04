"""Metadata-only duplicate census for snapshot Git object directories.
Does not read source/session contents, mutate snapshots or retain secret paths."""
import os,time,stat,collections,json,re
from pathlib import Path
root=Path.home()/'.local/state/antonina/opencode-service/data/opencode/snapshot'
seen=collections.defaultdict(list);stats=collections.Counter();repos=[]
now=time.time()
for project in root.iterdir():
 if not project.is_dir() or project.is_symlink():continue
 for repo in project.iterdir():
  obj=repo/'objects'
  if not obj.is_dir() or obj.is_symlink():continue
  try:
   # Snapshot repository metadata only.
   mt=max(repo.stat().st_mtime,(repo/'index').stat().st_mtime if (repo/'index').is_file() else 0)
   old=now-mt>=86400
  except OSError:continue
  rs=collections.Counter()
  for d in obj.iterdir():
   if not re.fullmatch('[0-9a-f]{2}',d.name) or not d.is_dir() or d.is_symlink():continue
   try:
    for f in d.iterdir():
     if not re.fullmatch('[0-9a-f]{38}',f.name):continue
     try:s=f.lstat()
     except OSError:continue
     if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid():continue
     sz=s.st_blocks*512
     if s.st_nlink!=1:rs['already-linked']+=sz;continue
     rs['loose']+=sz;rs['objects']+=1
     if old and now-s.st_mtime>=86400:
      rs['old-loose']+=sz
      seen[d.name+f.name].append((str(f),sz,s.st_size))
   except OSError:continue
  repos.append(dict(id=repo.name,project=project.name,old=old,**rs))
  stats.update(rs)
  stats['repos']+=1
  stats['old-repos']+=old
out=0;groups=0
for rows in seen.values():
 if len(rows)>1:
  groups+=1
  out+=sum(r[1] for r in rows)-min(r[1] for r in rows)
summary=dict(stats=stats,duplicate_old_groups=groups,potential_allocated_savings=out,largest=sorted(repos,key=lambda x:-x.get('old-loose',0))[:15],note='OID equality only; not yet bytes-verified, cannot justify deduplication by itself')
Path('snapshot-census.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2),flush=True)
