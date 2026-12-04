"""Desk-cached offer survey. No lease acquisition or publication."""
import json,re,itertools,collections
from pathlib import Path
P=Path('/var/lib/lubko/wd/viche-state/pnp/lbcert');d=json.loads((P/'gaps-cache.json').read_text());s={r['id']:r for r in json.loads((P/'status-cache.json').read_text())['gaps']}
rows=[];miss=collections.Counter()
for x in d['gaps']:
 if not x.get('offerable_now') or x.get('held_now') or x.get('pr_open'):continue
 st=x.get('statement','');title=x.get('title','')
 if not title.startswith('Ten-vertex C4-free') or not st.startswith('¬ (∀ t : ℕ, PEqualNP.MetaComplexity.HasCircuitSize 10'):continue
 E=[tuple(map(int,q)) for q in re.findall(r'\(x (\d+) && x (\d+)\)',st)]
 if not E:continue
 m=re.search(r'under (\d+) gates',title)
 if not m:continue
 bound=int(m[1])-1
 k=min(c.bit_count() for c in range(1024) if all(c>>a&1 or c>>b&1 for a,b in E))
 star=len(E)+k-1;miss[star-bound]+=1
 rows.append(dict(id=x['id'],edges=E,bound=bound,star=star,cover=k,points=s.get(x['id'],{}).get('points'),statement=st))
print('desk timestamp',d['desk_read_at'],'offers',len(rows),'star minus threshold',dict(miss))
hits=[r for r in rows if r['star']<=r['bound']]
print('direct hits',[(r['id'],r['star'],r['bound']) for r in hits][:30])
Path('graph-offers.json').write_text(json.dumps(rows,indent=2)+'\n')
