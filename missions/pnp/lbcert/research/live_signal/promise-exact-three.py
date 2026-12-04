import json,collections
from promise_small import search
x=json.load(open('promise-small-results.json'))
out=[]
for row in x:
    t=row['table'];mono=row['mono'];m=None;tests=[]
    for k in range(mono+1):
        for h in range(k+1):
            r=search(3,t,k-h,h)
            tests.append(dict(k=k-h,h=h,**r))
            if r['status']=='found':m=k;break
            assert r['status']=='none'
        if m is not None:break
    assert m is not None
    out.append(dict(table=t,mono=mono,general=m,tests=tests))
print('complete',len(out),'differences',collections.Counter(r['mono']-r['general'] for r in out))
open('promise-exact-three-results.json','w').write(json.dumps(out,indent=2))
