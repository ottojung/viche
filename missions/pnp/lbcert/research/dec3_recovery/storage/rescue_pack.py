"""Bounded lossless loose-object packing for the PnP mirror.
No ref changes, expiry, pruning of unique objects, or proof-state mutation.
Only exact verified redundant loose copies are removed by Git prune-packed.
"""
import contextlib,hashlib,json,os,re,stat,subprocess,tempfile,time
from pathlib import Path
from missions.pnp import mirror,mirror_storage,gitctl
GIB=1024**3;MIB=1024**2
def scan(repo,limit=128*MIB,max_objects=512):
 root=repo/'objects';rows=[]
 for d in root.iterdir():
  if not re.fullmatch('[0-9a-f]{2}',d.name) or not d.is_dir() or d.is_symlink():continue
  for f in d.iterdir():
   if not re.fullmatch('[0-9a-f]{38}',f.name):continue
   try:s=f.lstat()
   except FileNotFoundError:continue
   if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_nlink!=1:continue
   if time.time()-s.st_mtime<600:continue
   rows.append((s.st_blocks*512,d.name+f.name,f,mirror_storage.identity(s)))
 rows.sort(reverse=True);out=[];total=0
 for sz,oid,f,ident in rows:
  if len(out)>=max_objects:break
  if total+sz>limit:continue
  total+=sz;out.append((oid,f,ident,sz))
 return out,total
def call(args,seconds,floor,root,stdin=None,scratch=None):
 p=subprocess.Popen(args,stdin=stdin,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
 end=time.monotonic()+seconds
 try:
  while True:
   try:o,e=p.communicate(timeout=max(.1,min(2,end-time.monotonic())));break
   except subprocess.TimeoutExpired:
    if time.monotonic()>=end:raise TimeoutError('bounded pack command deadline')
    if floor and mirror_storage.available(root)<floor:raise OSError('disk floor')
    if scratch is not None and sum(x.stat().st_size for x in scratch.iterdir() if x.is_file())>256*MIB:raise OSError('scratch cap')
  if p.returncode:raise RuntimeError('git command failed: '+e[-300:])
  return o.strip()
 finally:
  if p.poll() is None:
   import signal
   try:os.killpg(p.pid,signal.SIGTERM)
   except ProcessLookupError:pass
   try:p.communicate(timeout=3)
   except subprocess.TimeoutExpired:
    try:os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    p.communicate()
def verify(repo,idx,expected,seconds=45):
 gd=['git','--git-dir='+str(repo)]
 o=call(gd+['verify-pack','-v',str(idx)],seconds,0,repo)
 got={l.split()[0] for l in o.splitlines() if l and re.fullmatch('[0-9a-f]{40}',l.split()[0])}
 if got!=set(expected):raise ValueError('verified pack membership mismatch')
 return len(got)
def fsync(path):
 fd=os.open(path,os.O_RDONLY)
 try:os.fsync(fd)
 finally:os.close(fd)
def emergency_ok(repo,available,report):
 # Only when refresh is already impossible for this precise reason.
 # This does NOT lower the mirror/Lean build reserves.
 return (8*GIB+512*MIB <= available < 12*GIB
         and report.get('status')=='deferred' and report.get('stage')=='reserve'
         and report.get('reason')=='mirror refresh deferred below 12 GiB reserve'
         and report.get('previous_revision') is not None
         and mirror.current(repo)==report.get('previous_revision'))

def batch(repo,apply=False,testing=False,emergency=False):
 repo=Path(repo).resolve();root=repo/'objects/pack'
 if not root.is_dir() or root.resolve()!=root:raise ValueError('unexpected pack directory')
 if not testing and repo!=Path(gitctl.MIRROR).resolve():raise ValueError('only PnP mirror allowed')
 lock=contextlib.nullcontext() if testing else mirror.lock()
 with lock:
  before=mirror_storage.available(root)
  report=mirror.report() if not testing else {}
  floor=8*GIB if emergency else 12*GIB
  if not testing:
   allowed=emergency_ok(repo,before,report) if emergency else before>=12*GIB and mirror.fresh(repo,report)
   if not allowed or mirror_storage.active_writers(repo):
    return dict(status='deferred',available=before,emergency=emergency)
  rows,total=scan(repo)
  if not rows:return dict(status='empty',available=before)
  if not apply:return dict(status='dry-run',count=len(rows),loose_bytes=total,available=before)
  gd=['git','--git-dir='+str(repo)]
  refs=mirror_storage.refs_snapshot(repo);wts=mirror_storage.worktrees_snapshot(repo)
  start=time.monotonic();oids=[r[0] for r in rows]
  # Stage in a unique directory, not the live pack namespace. Git verifies
  # its own object checksum and complete membership before installation.
  with tempfile.TemporaryDirectory(prefix='.viche-loose-',dir=root) as temp:
   d=Path(temp);lst=d/'objects.txt';lst.write_text('\n'.join(oids)+'\n')
   with lst.open() as inp:
    h=call(['nice','-n','12',*gd,'pack-objects','--delta-base-offset','--window=8','--depth=8','--threads=1','--window-memory=64m',str(d/'pack')],50,0 if testing else floor,root,inp,d)
   if not re.fullmatch('[0-9a-f]{40}',h):raise ValueError('unexpected pack hash')
   pack=d/f'pack-{h}.pack';idx=d/f'pack-{h}.idx'
   verify(repo,idx,oids)
   if pack.stat().st_size+idx.stat().st_size>256*MIB:raise ValueError('scratch cap exceeded')
   allocated=sum(p.stat().st_blocks*512 for p in (pack,idx))
   if allocated>=total:return dict(status='not-smaller',count=len(rows),loose_bytes=total,pack_bytes=allocated)
   if not testing and (mirror_storage.active_writers(repo) or mirror_storage.available(root)<floor+128*MIB):
    return dict(status='deferred-before-install')
   # No replacement of existing files. A pack is discoverable only after
   # its index appears. fsync before exposing and removing redundant copies.
   dstp=root/pack.name;dsti=root/idx.name
   if dstp.exists() or dsti.exists():raise ValueError('destination already present')
   fsync(pack);fsync(idx)
   os.link(pack,dstp)
   try:os.link(idx,dsti)
   except BaseException:
    # This process owns dstp, and no index was exposed.
    dstp.unlink();raise
   fsync(root)
   verify(repo,dsti,oids)
   # Confirm each selected object is actually present and readable using
   # the newly installed pack. Git prune-packed removes only duplicates.
   for oid,f,ident,sz in rows:
    if mirror_storage.identity(f.lstat())!=ident:raise ValueError('loose object changed')
   if mirror_storage.refs_snapshot(repo)!=refs or mirror_storage.worktrees_snapshot(repo)!=wts:
    return dict(status='deferred-changed-before-prune',count=len(rows))
   if not testing and mirror_storage.active_writers(repo):
    return dict(status='deferred-writer-before-prune',count=len(rows))
   call(gd+['prune-packed'],30,0,root)
   if mirror_storage.refs_snapshot(repo)!=refs or mirror_storage.worktrees_snapshot(repo)!=wts:
    raise ValueError('unexpected ref/worktree change')
   verify(repo,dsti,oids)
  return dict(status='packed',count=len(rows),loose_bytes=total,pack_bytes=allocated,
              available_before=before,available_after=mirror_storage.available(root),seconds=round(time.monotonic()-start,2),pack=h,emergency=emergency,refs_digest=mirror_storage.digest(refs),worktrees_digest=mirror_storage.digest(wts))
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');p.add_argument('--emergency',action='store_true');a=p.parse_args()
 try:r=batch(gitctl.MIRROR,a.apply,emergency=a.emergency)
 except BlockingIOError:r={'status':'busy'}
 print(json.dumps(r,sort_keys=True),flush=True)
