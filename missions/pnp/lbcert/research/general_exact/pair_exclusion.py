"""Native pair-cut tree cost screen for offline lower-bound drafts."""
import json,random,time,subprocess,re,itertools
from pathlib import Path
from general_core import active,full,compress,atomic

def screen(pairs,vs,k,seconds=12,limit=5000000):
    # Existing tree screen has paired true/false labels, ignores orientation.
    n=len(vs);P=len(pairs);pts=[x for x,y in pairs]+[y for x,y in pairs]
    ws=[sum((r>>i&1)<<j for j,r in enumerate(pts)) for i in vs]
    s=f'{n} {P} {k} {limit}\n'+'\n'.join(f'{x:x}' for x in ws)+'\n'
    st=time.monotonic()
    try:r=subprocess.run(['./pair_tree'],input=s,text=True,capture_output=True,check=True,timeout=seconds)
    except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-st)
    return dict(status=r.stdout.strip(),nodes=int(re.search('states=(\\d+)',r.stderr)[1]),seconds=time.monotonic()-st)

def main():
    base=json.load(open('exact-draft-metadata.json'))['bases'][0];t=base['table'];vs=base['active'];k=base['bound']-1
    rows=[sum((r>>j&1)<<i for j,i in enumerate(vs)) for r in range(1<<len(vs))]
    critical=[(x,x|(1<<i)) if not t>>x&1 else (x|(1<<i),x) for x in rows for i in vs if not x>>i&1 and (t>>x^t>>(x|(1<<i)))&1]
    assert all(not t>>z&1 and t>>o&1 for z,o in critical)
    results=[]
    for label,pairs in [('full-pairing',list(zip(base['zero'],base['one']))),('critical',critical)]:
        a=screen(pairs,vs,k);print(label,len(pairs),a,flush=True);results.append(dict(label=label,pairs=pairs,**a))
    if results[-1]['status']=='none':
        best=results[-1]
        # Deletion-only: never convert timeout or a found model into exclusion.
        rng=random.Random(20261202);order=critical[:];rng.shuffle(order)
        for p in order:
            if len(best['pairs'])<=len(vs):break
            ps=[x for x in best['pairs'] if x!=p]
            a=screen(ps,vs,k,seconds=2,limit=1500000)
            if a['status']=='none' and a['nodes']<=max(100000,best['nodes']*2):
                best=dict(label='reduced',pairs=ps,**a)
                print('reduced',len(ps),a,flush=True)
        results.append(best)
    atomic('pair-exclusion.json',results)
if __name__=='__main__':main()
