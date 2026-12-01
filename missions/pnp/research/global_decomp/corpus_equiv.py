"""Read-only pinned accepted-source census for newly observed equivalences."""
import argparse,json,sys,subprocess,time
from pathlib import Path
from missions.pnp.lbcert.research.value_exact import census
from missions.pnp.lbcert.generators.mono6_exact import gen
from missions.pnp.lbcert.research.residual5 import route
from missions.pnp import validate
p=argparse.ArgumentParser();p.add_argument('mirror',type=Path);p.add_argument('pin');p.add_argument('catalogue',type=Path);p.add_argument('output_dir',type=Path);a=p.parse_args()
root=a.output_dir;root.mkdir(parents=True,exist_ok=True);mirror=a.mirror;pin=a.pin
print('pin',pin,flush=True)
rev,num,facts,skips=census.accepted(mirror,pin,cache=root/'corpus.json')
print('files',num,'facts',len(facts),'skipped',skips,flush=True)
floor=census.QueryFloors(facts)
a=json.loads(a.catalogue.read_text())
results=[]
for q in a:
 t=gen.parse(q.get('statement',''))
 if t is None:continue
 if q['id'] not in ('L-meta-86777','L-meta-87139','L-meta-91938'):continue
 r=dict(gid=q['id'],table=t,pin=rev)
 l,ch=floor.lower(t,6);ld,cd=floor.lower(gen.dual(t),6)
 r.update(lower=l,dual_lower=ld,chain=ch,dual_chain=cd)
 print(q['id'],'lower',l,ld,flush=True)
 w=route.witness(t,6,0,max(l,ld),5)
 if w:r['upper']=len(w[0])
 for flip in (False,True):
  u=gen.dual(t) if flip else t
  fs=[f for f in floor.candidates(u,6) if f['kind']=='exact' and f['n']==6]
  if not fs:continue
  r.setdefault('exact_facts',[]).extend(fs)
  for f in sorted(fs,key=lambda f:f['bytes'])[:5]:
   if not w or len(w[0])!=f['lower']:continue
   try:
    raw,digest=gen.build(q,dict(table=t,upper=f['lower'],exact_floor=f['lower'],chain=[dict(kind='source',fact=f)],witness=w,dual=flip),mirror,rev)
    assert validate.validate(q,raw)==digest
    (root/(q['id']+'.lean')).write_bytes(raw);r['candidate']=digest;break
   except (ValueError,validate.InvalidCandidate) as e:r.setdefault('errors',[]).append(str(e)[:250])
  if r.get('candidate'):break
 results.append(r);(root/'corpus-equivalence-results.json').write_text(json.dumps(dict(revision=rev,files=num,facts=len(facts),results=results),indent=2)+'\n')
print('final',[(r['gid'],r.get('lower'),r.get('dual_lower'),r.get('upper'),bool(r.get('candidate'))) for r in results],flush=True)
