import json,time,subprocess,concurrent.futures
from pathlib import Path
from pack import encode,load
rows=json.load(open('rect-results.json'))
rows=[x for x in rows if x['status']=='none' and x['id']=='L-meta-124462']
def item(r):
 t,n,m,k=r['canonical'],r['n'],r['m'],r['k'];stem=f'{n}-{m}-{t}-{k}-partition';p=Path(stem+'.txt')
 st=time.monotonic()
 q=subprocess.run(['./dump_partition',str(p)],input=f'{n} {m} {k} 3000000 {t}\n',capture_output=True,text=True,check=True,timeout=150)
 if not q.stdout.startswith('none '):return dict(r,status=q.stdout.strip())
 raw,meta=encode(load(p),n,m,t,k)
 f=Path(stem+'.bin');f.write_bytes(raw)
 v=subprocess.run(['./verify_partition',str(n),str(m),str(t),str(k),str(f)],capture_output=True,text=True,check=True,timeout=90)
 p.unlink()
 return dict(r,**meta,verify=v.stdout.strip(),file=f.name,seconds=time.monotonic()-st)
out=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e:
 for x in e.map(item,rows):
  out.append(x);print(x,flush=True)
  Path('partition-cert-results.json').write_text(json.dumps(out,indent=2)+'\n')
