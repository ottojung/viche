import tempfile,subprocess,json
from pathlib import Path
from sparse_index import *
def cmd(path,*a):return subprocess.check_output(['git','-C',str(path),*a],stderr=subprocess.PIPE).decode().strip()
with tempfile.TemporaryDirectory() as d:
    root=Path(d);repo=root/'repo';repo.mkdir();cmd(repo,'init','-q')
    for f in ('README','lean/lean-toolchain','lean/PEqualNP/Defs.lean','lean/PEqualNP/Defs/X.lean','lean/PEqualNP/Library/Y.lean','tools/test','lean/PEqualNP/Outside/root.lean'):
        p=repo/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(f)
    for i in range(4000):
        p=repo/OUT/f'X_{i:05}.lean';p.write_text(str(i))
    cmd(repo,'add','.');cmd(repo,'-c','user.name=Test','-c','user.email=test@example.invalid','-c','commit.gpgsign=false','commit','-qm','fixture')
    base=cmd(repo,'rev-parse','HEAD');wt=root/'worker'
    cmd(repo,'worktree','add','--detach','--no-checkout',str(wt),base)
    cmd(wt,'sparse-checkout','set','--no-cone',*PATTERNS);cmd(wt,'reset','--hard',base)
    (wt/OUT).mkdir(parents=True,exist_ok=True)
    sig=semantic_index(wt);before={str(p.relative_to(wt)):p.read_bytes() for p in wt.rglob('*') if p.is_file() and p.name!='.git'}
    # Preserve untracked content in excluded tree: must refuse.
    (wt/OUT/'unique.lean').write_text('unique')
    assert convert(wt,repo/'.git',root/'log',True,True)['status']=='outside-content-or-lock'
    assert (wt/OUT/'unique.lean').read_text()=='unique';(wt/OUT/'unique.lean').unlink()
    assert convert(wt,repo/'.git',root/'log',False,True)['status']=='planned'
    result=convert(wt,repo/'.git',root/'log',True,True);print(result)
    assert result['status']=='converted' and result['saved']>0 and semantic_index(wt)==sig
    assert {str(p.relative_to(wt)):p.read_bytes() for p in wt.rglob('*') if p.is_file() and p.name!='.git'}==before
    # Verify ordinary git status does not expand sparse index on disk.
    ix=admin_for(wt,repo/'.git')/'index';n=alloc(ix);cmd(wt,'status','--porcelain')
    assert alloc(ix)==n
    # Full reversible restoration, with known object still in Git.
    cmd(wt,'sparse-checkout','disable')
    assert (wt/OUT/'X_03999.lean').read_text()=='3999'
    print('fixture exact semantic index and materialized files unchanged; full restoration passed')
