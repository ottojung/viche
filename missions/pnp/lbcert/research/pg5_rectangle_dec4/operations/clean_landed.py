"""Dry-run or remove clean, idle, already-landed operator worktrees.
Preserves all branches and refuses any untracked/ignored content.
No force, no lease workspaces, no canonical checkout modifications."""
import os,sys,subprocess,re,json,time
from pathlib import Path
from collections import Counter
ROOT=Path('/var/lib/lubko/wd/viche')
sys.path.insert(0,str(ROOT))
from missions.pnp import retention
def run(*a,timeout=30):
 return subprocess.check_output(a,cwd=ROOT,stderr=subprocess.PIPE,timeout=timeout)
def git(*a):return run('git','--no-optional-locks',*map(str,a))
def landed():
 p=Path('/var/lib/lubko/wd/viche-state/delivery/landed.jsonl')
 rows={}
 for line in p.read_text().splitlines():
  if not line.strip():continue
  e=json.loads(line)
  if e.get('office')=='operator' and e.get('branch','').startswith('delivery/pnp-'):
   h=e.get('head','');c=e.get('candidate','')
   if re.fullmatch(r'[0-9a-f]{40}',h) and re.fullmatch(r'[0-9a-f]{40}',c):
    rows[h]=(e['branch'],c)
 return rows
def caches_only(p):
 rows=retention.names(git('-C',p,'status','--porcelain=v1','-z','--untracked-files=all','--ignored=matching'))
 dirs=[]
 for r in rows:
  if not r.startswith('!! '):return None
  q=p/r[3:].rstrip('/')
  if q.name!='__pycache__' or q.is_symlink() or not q.is_dir() or q.resolve()!=q:return None
  for f in q.iterdir():
   if f.suffix!='.pyc' or f.is_symlink() or not f.is_file() or f.stat().st_uid!=os.getuid():return None
  dirs.append(q)
 return dirs
def worktrees():
 for block in git('worktree','list','--porcelain').decode().strip().split('\n\n'):
  r=dict(x.split(' ',1) for x in block.splitlines() if ' ' in x)
  p=Path(r.get('worktree','/'))
  if p.parent!=Path.home() or not p.name.startswith('viche-pnp-'):continue
  if 'branch' not in r or r.get('locked'):continue
  yield p,r.get('HEAD',''),r['branch'].removeprefix('refs/heads/')
def check(p,head,branch,records):
 if head not in records:return 'not_landed'
 delivery,land=records[head]
 if subprocess.run(['git','merge-base','--is-ancestor',land,'main'],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode:return 'landing_not_on_main'
 if p.is_symlink() or not p.is_dir():return 'path'
 if git('-C',p,'rev-parse','HEAD').decode().strip()!=head:return 'head_changed'
 if caches_only(p) is None:return 'dirty_or_ignored'
 if not retention.idle(p) or not retention.extra_clear(p):return 'busy'
 return 'eligible'
def main():
 apply='--apply' in sys.argv;cap=int(sys.argv[1]) if len(sys.argv)>1 else 10
 recs=landed();counts=Counter();out=[];start=time.monotonic()
 for p,h,b in sorted(worktrees(),key=lambda x:x[0].stat().st_mtime):
  if len(out)>=cap or time.monotonic()-start>240:break
  try:
   s=check(p,h,b,recs);counts[s]+=1
   if s!='eligible':continue
   sz=int(run('du','-sk',str(p)).split()[0])*1024
   r=dict(path=str(p),head=h,branch=b,delivery=recs[h][0],landing=recs[h][1],allocated_bytes=sz,status='eligible')
   if apply:
    if check(p,h,b,landed())!='eligible':r['status']='changed_before_remove'
    else:
     # No --force. git itself refuses changed worktrees. Branch stays.
     caches=caches_only(p)
     assert caches is not None
     for q in caches:
      for f in q.iterdir():
       assert f.suffix=='.pyc' and not f.is_symlink() and f.is_file()
       f.unlink()
      q.rmdir()
     if caches_only(p)!=[] or not retention.idle(p) or not retention.extra_clear(p):
      raise RuntimeError('changed before remove')
     git('worktree','remove',p)
     assert git('rev-parse',f'refs/heads/{b}').decode().strip()==h
     r['status']='removed'
   print(r,flush=True);out.append(r)
  except (OSError,subprocess.SubprocessError,RuntimeError,ValueError) as e:
   counts['uncertain']+=1;print('skip',str(p),type(e).__name__,flush=True)
  Path('worktree-audit.json').write_text(json.dumps(dict(apply=apply,counts=counts,rows=out),indent=2)+'\n')
 print('FINAL',dict(counts),'eligible bytes',sum(x['allocated_bytes'] for x in out),'seconds',time.monotonic()-start,flush=True)
 Path('worktree-audit.json').write_text(json.dumps(dict(apply=apply,counts=counts,rows=out),indent=2)+'\n')
if __name__=='__main__':main()
