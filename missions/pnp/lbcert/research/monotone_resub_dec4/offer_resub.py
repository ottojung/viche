"""Evaluate constructive improvement on historical and live-offered witnesses."""
import json,time
from pathlib import Path
from mono_resub import optimize,gen
root=Path('/var/lib/lubko/wd/viche')
gaps=Path('/var/lib/lubko/wd/viche-state/pnp/lbcert/gaps-cache.json')
g={x['id']:x for x in json.loads(gaps.read_text())['gaps']}
rows=json.loads((root/'missions/pnp/lbcert/research/live_signal/paid-results.json').read_text())
# Snapshot offerability is a prioritization hint, not a live lease.
rows.sort(key=lambda r:(not bool(g.get(r['id'],{}).get('offerable_now')),r['upper']-r['lower'],r['id']))
out=[];end=time.monotonic()+240
for r in rows:
    if time.monotonic()>=end:break
    if r['id'] in ('L-meta-79820','L-meta-79856'):continue
    assert gen.valid((r['n'],r['table'],r['upper']),r['witness'])
    q=optimize(r['n'],r['table'],r['witness'],min(8,max(.1,end-time.monotonic())))
    d=dict(id=r['id'],table=r['table'],n=r['n'],prior_lower=r['lower'],offered=bool(g.get(r['id'],{}).get('offerable_now')),**q)
    out.append(d);Path('offer-resub-results.json').write_text(json.dumps(out,indent=2)+'\n')
    print('RESULT',r['id'],r['upper'],len(q['solution'][0]),'offer',d['offered'],flush=True)
print('SUMMARY',len(out),sum(len(x['solution'][0])<x['initial'] for x in out),sum(len(x['solution'][0])==x['prior_lower'] for x in out),flush=True)
