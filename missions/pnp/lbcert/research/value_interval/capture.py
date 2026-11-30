import argparse,hashlib,json,pathlib,random,re,sys
root=pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0,str(root))
from missions.pnp.lbcert.generators.gateelim import bounds
parser=argparse.ArgumentParser()
parser.add_argument('catalog',type=pathlib.Path)
parser.add_argument('output',type=pathlib.Path)
parser.add_argument('--limit',type=int,default=240)
a=parser.parse_args()
p=a.catalog
raw=p.read_bytes();doc=json.loads(raw)
pat=re.compile(r'HasCircuitSize 7 \(fun x : Fin 7 → Bool => \((\d+) : ℕ\)')
rows=[]
for q in doc['gaps']:
    if q.get('kind')!='value' or q.get('offerable_now') is not True or q.get('pr_open')!=0:continue
    m=pat.search(q.get('template',''))
    if not m:continue
    t=int(m[1])
    if not all(not(t>>r&1) or t>>(r|1<<i)&1 for r in range(128) for i in range(7)):continue
    rows.append(dict(gid=q['id'],n=7,table=t,max=q['value_max'],imports=q['imports'],template=q['template'],file_form=q['file_form'],value_holes=q['value_holes'],polarity=[0]*7))
rows.sort(key=lambda x:x['gid'])
count=len(rows);rows=random.Random(20261130).sample(rows,min(len(rows),a.limit))
for r in rows:
    f=bounds.normalize(x for x in range(128) if r['table']>>x&1)
    r['binary_floor']=bounds.lower(f)[0]
out=dict(source_sha256=hashlib.sha256(raw).hexdigest(),catalog_at=doc.get('updated_at'),population=count,rows=rows)
a.output.write_text(json.dumps(out,indent=2)+'\n')
print('captured',len(rows),'of',count,'catalogue',out['catalog_at'],out['source_sha256'],flush=True)
