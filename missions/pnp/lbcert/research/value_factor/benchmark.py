"""Reproduce the pinned 403-row upper-bound experiment; no lease or Lean I/O."""
import argparse
import collections
import json
from pathlib import Path
import time

if __package__:
    from .factoring import decreasing, replay
    from .rewrite import rewrite
else:
    from factoring import decreasing, replay
    from rewrite import rewrite


def benchmark(rows, budget=.1, trials=32):
    counts=collections.Counter();out=[];start=time.monotonic()
    for q in rows:
        t,n=q['table'],q['n']
        old=q.get('upper'); witness=q.get('witness')
        if witness is not None and not replay(t,n,*witness):
            raise ValueError('historical witness mismatch')
        r=decreasing(t,n,budget,trials)
        if r is not None:
            k=len(r[0]);counts['factor_witness']+=1
            if old is None:counts['new_witness']+=1
            elif k<old:counts['factor_improved']+=1
            elif k==old:counts['factor_equal']+=1
            else:counts['factor_worse']+=1
            if old is None or k<old:witness=r
        if witness is None:
            counts['no_witness']+=1
            continue
        k0=len(witness[0]);g,o=rewrite(n,*witness,seconds=budget)
        k=len(g);counts['combined_witness']+=1
        if k<k0:counts['rewrite_improved']+=1
        if old is not None and k<old:counts['total_improved']+=1
        if k<q['lower']:raise ValueError('inconsistent numerical bounds')
        if k==q['lower'] and old!=k:counts['new_restriction_matches']+=1
        if q.get('binary_floor')==k and old!=k:counts['new_binary_matches']+=1
        if old is None or k<old:
            out.append(dict(gid=q['gid'],table=t,old_upper=old,upper=k,
                            lower=q['lower'],binary_floor=q.get('binary_floor'),
                            witness=[g,o]))
    return dict(counts=dict(counts),seconds=round(time.monotonic()-start,2),rows=out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('inputs',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--budget',type=float,default=.1)
    p.add_argument('--trials',type=int,default=32)
    a=p.parse_args();d=json.loads(a.inputs.read_text())
    r=benchmark(d['rows'],a.budget,a.trials)
    print(json.dumps({k:v for k,v in r.items() if k!='rows'},sort_keys=True),flush=True)
    a.output.write_text(json.dumps(r,indent=2)+'\n')

