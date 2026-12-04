import json,math
from pathlib import Path
r=[]
for f in Path('.').glob('mixed223-*.log'):
 lines=f.read_text().splitlines()
 if not lines or not lines[-1].startswith('p='):continue
 r.append({k:int(v) for k,v in (x.split('=') for x in lines[-1].split())})
r.sort(key=lambda q:q['p']);primes=[q['p'] for q in r if q['raw_matches']==q['normalized_nonconstant']==0]
P=math.prod(primes);out=dict(primes=primes,prime_product=P,minimum_spread=3*P,excluded_through=3*P-1,counts=r)
Path('mixed223-bounds.json').write_text(json.dumps(out,indent=2)+'\n')
print({k:v for k,v in out.items() if k!='counts'})
