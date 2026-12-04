"""Direct free-complement lower-bound probes; no Lean claims."""
import json,sys
from pathlib import Path
sys.path.insert(0,'/var/lib/lubko/wd/viche/missions/pnp/lbcert/research/ordered_live')
from live_search import run
out=[]
for r in json.load(open('mono-resub-results.json')):
    for k in (10,11):
        a=run(r['table'],6,k,seconds=45,cap=12000000)
        out.append(dict(id=r['id'],table=r['table'],n=6,bound_tested=k,**a))
        print(r['id'],k,a['status'],a.get('nodes'),a['seconds'],flush=True)
        Path('direct-floor-results.json').write_text(json.dumps(out,indent=2)+'\n')
        if a['status'] in ('timeout','limit','found'):break
