import json
from pathlib import Path
from exact_candidate import build
from decomp import replay
from pair_exclusion import screen
from general_core import atomic
from missions.pnp import validate
D=Path(__file__).resolve().parent
def main():
 rows={q['packet']['id']:q['packet'] for q in json.load(open('sketch-snapshot.json'))['rows']}
 decomp={r['id']:r for r in json.load(open('decomp-results.json'))}
 old=json.load(open(D/'prior-paid-sat.json'))
 goals=json.load(open('goal-bounds.json'));extra=json.load(open('targeted.json'))+json.load(open('goal-residuals.json'))
 lib=json.load(open('binary-live.json'));out=[]
 for q in goals:
  gid=q['id']
  if q['lower']!=q['upper']:continue
  t=q['table'];r=decomp[gid]
  if 'witness' in r:
   g,o=r['witness'];replay(6,t,g,o);assert o==6+len(g)-1
   w=dict(table=t,gates=[(op,a[0],a[-1]) for op,a in g])
  else:
   w=next((x for x in old if x['id']==gid and x['status']=='witness'),None)
  if w is None:continue
  p,meta,gap=build(rows[gid],w,lib,extra)
  meta['static_sha256']=validate.validate(gap,p.encode())
  for b in meta['bases']:
   b['pair_screen']=screen(list(zip(b['zero'],b['one'])),b['active'],b['bound']-1,seconds=12,limit=5000000)
  Path(gid+'-exact-draft.lean').write_text(p)
  atomic(gid+'-draft-metadata.json',meta)
  out.append(dict(id=gid,packet=rows[gid],witness=w,meta=meta))
  print('draft',gid,meta['static_sha256'],[(b['bound'],b['pair_screen']) for b in meta['bases']],flush=True)
 atomic('exact-followup.json',out)
if __name__=='__main__':main()
