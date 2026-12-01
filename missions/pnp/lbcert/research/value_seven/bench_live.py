"""Read-only reproducible historical evaluation; no desk, compiler receipts or publication."""
import argparse
import collections
import concurrent.futures as cf
import json
from pathlib import Path
import statistics
import time

import live_exact as live
import lease_route
import factoring
import rewrite

def seven_rows():
    here=Path(__file__).parent
    rows=json.loads((here/'increasing-benchmark.json').read_text())['rows']
    rows += [q for q in json.loads((here/'benchmark.json').read_text())['numerical_rows']
             if q.get('polarity')==[1]*7]
    return [q for q in rows if q.get('witness') and q['upper']>lease_route.binary_bound(q['table'])]

def six_rows():
    rows=json.loads((Path(__file__).parent.parent/'value_exact/results-1735.json').read_text())['rows']
    return [q for q in rows if q.get('upper') is not None and q['upper']>q['lower']]

def seven(q):
    r,s=live.candidate(q)
    r.update(gid=q['gid'],k=q['upper'],baseline=lease_route.binary_bound(q['table']))
    if s is not None:r.update(static=True,digest=s[2],bytes=len(s[1]))
    return r

def six(q):
    t=q['table'];gid=q['gid'];n=6
    paid=live.polarity(t,n)
    if paid is None:return dict(gid=gid,status='unsupported')
    w=(factoring.decreasing if paid else factoring.synthesize)(t,n,seconds=.15,trials=48)
    if w is None:return dict(gid=gid,status='no-witness')
    w=rewrite.rewrite(n,*w,seconds=.1)
    k=len(w[0])
    f=f"PEqualNP.MetaComplexity.HasCircuitSize 6 (fun x : Fin 6 → Bool => ({t} : ℕ).testBit (PEqualNP.MetaComplexity.tableIndex x))"
    # Synthetic packet for historical arithmetic and source-shape tests only.
    p=dict(gid=gid,table=t,max=100,imports=['PEqualNP.Defs'],
           template=f+' @@VALUE@@ ∧ ∀ t : ℕ, '+f+' t → @@VALUE@@ ≤ t',
           file_form='lean/PEqualNP/Outside/V_'+gid[2:].replace('-','_')+'__k<k>.lean',
           value_holes=2,upper=k,witness=w)
    r,s=live.candidate(p,seconds=1.5,n=n)
    r.update(gid=gid,k=k,baseline=q['lower'],old_upper=q['upper'])
    if s is not None:r.update(static=True,digest=s[2],bytes=len(s[1]))
    return r

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('width',choices=['6','7'])
    p.add_argument('output',type=Path)
    p.add_argument('--workers',type=int,choices=[1,2],default=1)
    a=p.parse_args()
    rows,run=(six_rows(),six) if a.width=='6' else (seven_rows(),seven)
    out=[];start=time.monotonic()
    with cf.ProcessPoolExecutor(max_workers=a.workers) as ex:
        for r in ex.map(run,rows):
            out.append(r)
            a.output.write_text(json.dumps(out,indent=2)+'\n')
    print(collections.Counter(r['status'] for r in out))
    ok=[r for r in out if r.get('static')]
    print('static',len(ok),'wall',round(time.monotonic()-start,3),
          'median screen seconds',statistics.median(r['seconds'] for r in ok) if ok else None)
if __name__=='__main__':main()
