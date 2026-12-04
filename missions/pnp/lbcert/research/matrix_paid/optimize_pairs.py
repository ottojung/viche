"""Optimize finite-check pair order/subsets on sampled failures, then
re-run the actual complete untrusted tree for every retained candidate."""
import json,collections,subprocess,concurrent.futures,time
from pathlib import Path
def screen(t,k,pp,secs=25):
    text=f'5 5 {k} 8000000 {t} {len(pp)}\n'+'\n'.join(f'{a} {b}' for a,b in pp)+'\n'
    st=time.monotonic()
    try:
        x=subprocess.run(['./pair_tree'],input=text,text=True,capture_output=True,check=True,timeout=secs)
    except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-st),[]
    q=x.stdout.split()
    r=dict(status=q[0],nodes=int(q[1]),expanded=int(q[2]),starts=int(q[3]),pair_tests=int(q[4]),wire_tests=int(q[5]),seconds=time.monotonic()-st)
    samples=[int(l.split()[1],16) for l in x.stderr.splitlines() if l.startswith('sample ')]
    return r,samples
def order(samples,n):
    # exact greedy set cover on the sampled invalid states. Bitsets avoid
    # quadratic scans; remaining pairs ordered by individual frequency.
    todo=(1<<len(samples))-1;index=[0]*n
    for j,s in enumerate(samples):
        while s:
            b=s&-s;i=b.bit_length()-1;s^=b
            index[i]|=1<<j
    out=[]
    while todo:
        i=max((i for i in range(n) if i not in out),key=lambda j:(index[j]&todo).bit_count())
        hit=index[i]&todo
        if not hit:raise ValueError('sample with no failed pair')
        out.append(i);todo&=~hit
    head=len(out)
    out.extend(sorted(set(range(n))-set(out),key=lambda j:-index[j].bit_count()))
    return out,head
def item(r):
    t=r['table'];k=r['k']-1;pp=[tuple(x) for x in r['best']['pairs']]
    b,s=screen(t,k,pp)
    row=dict(id=r['id'],table=t,k=k+1,baseline=dict(pairs=len(pp),**b),attempts=[],best=None)
    if b['status']!='none':return row
    best=dict(pairs=pp,**b)
    o,head=order(s,len(pp))
    row.update(samples=len(s),greedy_head=head)
    for z in sorted({min(len(pp),head),min(len(pp),head+4),min(len(pp),head+8),len(pp)}):
        q=[pp[i] for i in o[:z]]
        x,_=screen(t,k,q,secs=20)
        row['attempts'].append(dict(pairs=len(q),**x))
        if x['status']=='none' and x['wire_tests']<best['wire_tests']:best=dict(pairs=q,**x)
    row['best']=best
    return row
if __name__=='__main__':
    rows=json.load(open('tree-paid.json'));rows=[r for r in rows if r['best']]
    rows.sort(key=lambda r:r['best']['nodes'])
    # Six varied cost cases: four eight-gate proofs and two nine-gate proofs.
    rows=rows[:6];out=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e:
        for r in e.map(item,rows):
            out.append(r);b=r['baseline'];q=r['best'];print(r['id'],r.get('greedy_head'),b.get('wire_tests'),q and q['wire_tests'],q and len(q['pairs']),flush=True)
            Path('optimized-pairs.json').write_text(json.dumps(out,indent=2)+'\n')
    print('final',len(out),flush=True)
