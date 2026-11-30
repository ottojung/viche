"""Static-only replay/emission using independently reviewed binary builder."""
import argparse,json,pathlib,sys
p=argparse.ArgumentParser()
p.add_argument('emitter_root',type=pathlib.Path)
p.add_argument('historical_input',type=pathlib.Path)
p.add_argument('historical_results',type=pathlib.Path)
p.add_argument('fresh_input',type=pathlib.Path)
p.add_argument('fresh_results',type=pathlib.Path)
p.add_argument('output',type=pathlib.Path)
a=p.parse_args()
ROOT=a.emitter_root.resolve()
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'missions/pnp/lbcert/research/value_seven'))
import binary
from census7 import audit
from missions.pnp import validate
inputs=[
 ('historical',a.historical_input,a.historical_results),
 ('fresh',a.fresh_input,a.fresh_results)]
results=[]
for label,source,report in inputs:
    r={q['gid']:q for q in json.loads(source.read_text())['rows']}
    for q in json.loads(report.read_text())['rows']:
        x=r[q['gid']];floor=q['floor']
        if floor!=x.get('binary_floor'):continue
        w=next((w for w in q['witnesses'] if w and len(w[0])==floor),None)
        if w is None:continue
        if not audit(q['table'],*w):raise ValueError('independent scalar replay failed')
        x=dict(x,upper=floor,witness=w,polarity=[0]*7)
        try:
            meta,data,digest=binary.build(x)
            if digest!=validate.validate(meta,data):raise ValueError('static digest mismatch')
            d=dict(cohort=label,gid=q['gid'],k=floor,status='static_candidate',sha256=digest,bytes=len(data),witness=w)
        except (ValueError,validate.InvalidCandidate) as e:
            d=dict(cohort=label,gid=q['gid'],k=floor,status='refused',reason=str(e)[:200])
        results.append(d);print(label,d['gid'],d['status'],d.get('k'),d.get('bytes'),d.get('reason',''),flush=True)
a.output.write_text(json.dumps(results,indent=2)+'\n')
from collections import Counter
print('summary',Counter((r['cohort'],r['status']) for r in results))
