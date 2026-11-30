import json,sys,time
from pathlib import Path
from collections import Counter
from bounds import combined,base
d=json.load(open(sys.argv[1]));c=Counter();out=[];start=time.monotonic()
for r in d['rows']:
    t=r['table'];f=base.normalize(i for i in range(128) if t>>i&1)
    b,m,k=combined(f);u=r.get('best',r.get('upper'))
    if not b<=k<=m or u is not None and m>u:raise AssertionError((r,b,m,k,u))
    c['cases']+=1;c['monotone_raised']+=m>b;c['total_raised']+=k>b
    c['exact_added']+=u is not None and u==k and u>b
    if m>b:out.append(dict(id=r['id'],table=t,binary=b,monotone=m,total=k,upper=u))
    if c['cases']%40==0:print(dict(c),round(time.monotonic()-start,2),flush=True)
Path(sys.argv[2]).write_text(json.dumps(dict(counts=dict(c),seconds=time.monotonic()-start,raised=out),indent=2)+'\n')
print(dict(c),round(time.monotonic()-start,2),flush=True)
