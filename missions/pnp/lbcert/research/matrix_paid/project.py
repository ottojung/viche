"""Row-sampling for rigorous finite lower-bound candidates.
Every projection is a relaxation of agreement on all 25 one-hot pairs.
A timeout or an unsuccessful witness search never certifies an exclusion.
"""
import json,subprocess,time,random
from pathlib import Path
def project(t,cells):
    assert cells and len(set(cells))==len(cells) and all(0<=c<25 for c in cells)
    w=[sum(1<<j for j,c in enumerate(cells) if (c//5==i if i<5 else c%5==i-5)) for i in range(10)]
    g=sum((t>>c&1)<<j for j,c in enumerate(cells))
    return w,g
def pairs(g,n):
    return [(i,j) for i in range(n) if g>>i&1 for j in range(n) if not g>>j&1]
def run(t,cells,k,tree=False,seconds=10,cap=3000000):
    w,g=project(t,cells);n=len(cells)
    if not 0<g<(1<<n)-1:return dict(status='constant')
    st=time.monotonic()
    if tree:
        pp=pairs(g,n)
        s=f'10 {n} {k} {cap} {g} {len(pp)}\n'+'\n'.join(f'{a} {b}' for a,b in pp)+'\n'+' '.join(map(str,w))+'\n'
    else:s=f'10 {n} {k} {cap} {g}\n'+' '.join(map(str,w))+'\n'
    try:
        r=subprocess.run(['./project_tree' if tree else './project_paid'],input=s,text=True,capture_output=True,check=True,timeout=seconds).stdout.split()
        return dict(status=r[0],nodes=int(r[1]),expanded_or_hits=int(r[2]),starts=int(r[3]),seconds=time.monotonic()-st)
    except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-st)
def search(t,k,seconds=180,seed=74):
    end=time.monotonic()+seconds;cells=list(range(25));rng=random.Random(seed)
    base=run(t,cells,k,seconds=20);print('base',base,flush=True)
    if base['status']!='none':return None
    history=[dict(cells=cells,**base)];best=cells
    # Try multiple deletion orders; preserve all validated intermediate samples.
    for z in range(3):
        if time.monotonic()>=end:break
        cells=list(range(25));order=cells[:];rng.shuffle(order)
        for c in order:
            if time.monotonic()>=end:break
            if c not in cells:continue
            q=[x for x in cells if x!=c]
            r=run(t,q,k,seconds=min(8,max(.1,end-time.monotonic())),cap=300000)
            history.append(dict(cells=q,**r))
            if r['status']=='none':
                cells=q
                print('reduced',len(cells),r['nodes'],flush=True)
                if len(cells)<len(best):best=cells
        print('restart',z,'cells',len(cells),flush=True)
    # Test the Lean-shaped search on the cheapest retained samples,
    # and on the shortest one. A reduced sample can also weaken pruning.
    candidates=sorted((r for r in history if r['status']=='none'),key=lambda r:r['nodes']*len(r['cells'])**2)
    opts=[];seen=set()
    for r in candidates[:4]+[dict(cells=best),dict(cells=list(range(25)))]:
        c=r['cells'];key=tuple(c)
        if key in seen:continue
        seen.add(key)
        x=run(t,c,k,tree=True,seconds=45,cap=20000000)
        print('tree',len(c),x,flush=True)
        opts.append(dict(cells=c,**x))
    return dict(table=t,k=k,best=best,history=history,tree=opts)
if __name__=='__main__':
    import sys
    t,k=map(int,sys.argv[1:3]);r=search(t,k,seconds=float(sys.argv[4]) if len(sys.argv)>4 else 180)
    Path(sys.argv[3]).write_text(json.dumps(r,indent=2)+'\n')
