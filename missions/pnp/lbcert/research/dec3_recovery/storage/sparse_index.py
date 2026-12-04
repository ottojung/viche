"""Lossless cone-sparse layout for checkouts excluding exactly Outside.

Research prototype: no lease, source, branch, Git object or audit-record
deletion. Existing checkouts are converted only when terminal, clean,
exactly bound, with empty excluded subtree and unchanged index semantics.
"""
import os, re, json, stat, time, hashlib, subprocess, tempfile, contextlib
from pathlib import Path
from missions.pnp import config, gitctl, retention, assignment, state, staff
OUT = 'lean/PEqualNP/Outside'
PATTERNS = ['/*', '!/'+OUT+'/']
SIMPLE = re.compile(r'[a-zA-Z0-9_.-]+')
ENV = dict(os.environ, GIT_OPTIONAL_LOCKS='0')
# Refuse inherited Git environment overrides. All commands pin repo/cwd.
for k in list(ENV):
    if k in ('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES'):
        del ENV[k]
def git(path,*args,seconds=20):
    return subprocess.check_output(['git','--no-optional-locks','-C',str(path),*args],
        env=ENV,stderr=subprocess.PIPE,timeout=seconds)
def tree(mirror,base,prefix):
    ref=base+(':'+prefix if prefix else '')
    raw=subprocess.check_output(['git','--git-dir='+str(mirror),'ls-tree','-d','--name-only','-z',ref],env=ENV,timeout=15)
    return [os.fsdecode(x) for x in raw.split(b'\0') if x]
def cones(mirror,base):
    """Cone selection of sibling directories on every ancestor of Outside.
    Parent files are included by the cone rule. A sibling at the deepest
    level is needed to ensure that parent itself is included.
    """
    parts=OUT.split('/');result=[]
    for i,part in enumerate(parts):
        prefix='/'.join(parts[:i]);dirs=tree(mirror,base,prefix)
        if part not in dirs or any(not SIMPLE.fullmatch(x) or x in ('.','..') for x in dirs):
            return None
        siblings=[d for d in dirs if d!=part]
        if i==len(parts)-1 and not siblings:return None
        result.extend('/'.join([*parts[:i],d]) for d in siblings)
    return sorted(result)
def semantic_index(path):
    """Expanded stage/mode/object/path/skip flags, not the physical index format."""
    raw=git(path,'ls-files','-v','--stage','-z')
    n=0
    for row in raw.split(b'\0'):
        if not row:continue
        meta,name=row.split(b'\t',1);flag,mode,oid,stage=meta.split()
        assert stage==b'0' and flag==(b'S' if name.startswith((OUT+'/').encode()) else b'H'), ('unexpected index flags',flag,stage)
        n+=1
    return hashlib.sha256(raw).hexdigest(),n
def empty_outside(path):
    p=path
    for s in OUT.split('/'):
        p=p/s
        if p.is_symlink() or (p.exists() and not p.is_dir()):return False
    return not p.exists() or not any(p.iterdir())
def admin_for(path,mirror):
    marker=path/'.git'
    if not marker.is_file() or marker.is_symlink():return None
    m=marker.read_text().strip()
    if not m.startswith('gitdir: '):return None
    d=Path(m[8:])
    if not d.is_absolute():d=path/d
    d=d.resolve()
    if d.parent!=(Path(mirror)/'worktrees').resolve():return None
    if Path((d/'gitdir').read_text().strip()).resolve()!=marker.resolve():return None
    return d
def alloc(p):return p.stat().st_blocks*512
def atomic_bytes(p,raw,mode):
    fd,tmp=tempfile.mkstemp(prefix='.sparse-restore-',dir=p.parent)
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(raw);f.flush();os.fsync(f.fileno());os.fchmod(f.fileno(),mode)
        os.replace(tmp,p)
        fd=os.open(p.parent,os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def log(p,**row):
    row=dict(at=time.time(),**row)
    with p.open('a') as f:
        f.write(json.dumps(row,sort_keys=True)+'\n');f.flush();os.fsync(f.fileno())
def convert(path,mirror,logfile,apply=False,testing=False):
    path=Path(path);mirror=Path(mirror)
    if path.resolve()!=path or not path.is_dir():return {'status':'unusual-path'}
    a=assignment.workspace(path) if not testing else ('fixture',path,None)
    if not a or (not testing and a[1]!=path):return {'status':'unbound'}
    gap=a[0]
    if not testing and mirror.resolve()!=Path(gitctl.MIRROR).resolve():raise ValueError('wrong mirror')
    with contextlib.ExitStack() as stack:
        if not testing:
            stack.enter_context(staff.staffing_lock());stack.enter_context(retention.gap_lock(gap))
            if not retention.terminal(state.load(gap)) or not assignment.binding(path):return {'status':'nonterminal'}
        admin=admin_for(path,mirror)
        if not admin:return {'status':'unverified-admin'}
        ix=admin/'index';cfg=admin/'config.worktree';sp=admin/'info/sparse-checkout'
        if not all(p.is_file() and not p.is_symlink() for p in (ix,cfg,sp)):return {'status':'missing-metadata'}
        if sp.read_text().splitlines()!=PATTERNS:return {'status':'not-default-sparse'}
        if (admin/'index.lock').exists() or not empty_outside(path):return {'status':'outside-content-or-lock'}
        if git(path,'config','--get','core.sparseCheckoutCone').strip()!=b'false':return {'status':'not-noncone'}
        if git(path,'config','--get','extensions.worktreeConfig').strip()!=b'true':return {'status':'no-worktree-config'}
        base=git(path,'rev-parse','HEAD').decode().strip()
        roots=cones(mirror,base)
        if not roots:return {'status':'no-exact-cone'}
        if git(path,'status','--porcelain=v1','-uno'):return {'status':'dirty-tracked'}
        sig,n=semantic_index(path);before=alloc(ix)
        # Do not attempt even a no-op if the expected saving is small.
        if before<128*1024:return {'status':'too-small'}
        if not testing:
            if not retention.idle(path) or not retention.extra_clear(path) or not retention.extra_clear(admin):
                return {'status':'in-use'}
        row=dict(gap=gap,path=str(path),base=base,index=str(ix),entries=n,before=before,signature=sig)
        if not apply:
            log(logfile,status='planned',**row)
            return dict(status='planned',**row)
        # Save exact per-worktree metadata for rollback until post-check.
        # Keep a recoverable backup if the process is killed unexpectedly.
        backup=admin/'.viche-sparse-index-backup'
        if backup.exists():return {'status':'unfinished-backup'}
        if not empty_outside(path) or (admin/'index.lock').exists():return {'status':'changed'}
        backup.mkdir(mode=0o700)
        originals={}
        done=False
        try:
            for q in (ix,cfg,sp):
                b=backup/q.name;raw=q.read_bytes();mode=stat.S_IMODE(q.stat().st_mode)
                atomic_bytes(b,raw,mode);originals[q]=(raw,mode)
            log(logfile,status='applying',**row)
            git(path,'sparse-checkout','set','--cone','--sparse-index',*roots)
            actual=git(path,'ls-files','--sparse','-v','--stage','-z')
            if not any(x.endswith(b'\t'+(OUT+'/').encode()) and b'040000 ' in x for x in actual.split(b'\0')):
                raise ValueError('excluded subtree not represented by sparse tree')
            if semantic_index(path)!=(sig,n) or git(path,'status','--porcelain=v1','-uno') or not empty_outside(path):
                raise ValueError('changed index semantics or materialization')
            after=alloc(ix)
            if after>=before:raise ValueError('no saving')
            done=True;log(logfile,status='converted',after=after,saved=before-after,**row)
            return dict(status='converted',after=after,saved=before-after,**row)
        finally:
            if not done:
                for q,(raw,mode) in originals.items():atomic_bytes(q,raw,mode)
                log(logfile,status='rolled-back',**row)
            # Only this process's own exact rollback copies.
            for b in backup.iterdir():b.unlink()
            backup.rmdir()
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('path');p.add_argument('--apply',action='store_true')
    a=p.parse_args()
    print(json.dumps(convert(Path(a.path),Path(gitctl.MIRROR),Path('index-migration.jsonl'),a.apply),sort_keys=True))
