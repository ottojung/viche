import json,sys,time
from collections import Counter
from pathlib import Path
from general import lower
d=json.load(open(sys.argv[1]));rows=d['rows'];out=[];c=Counter();start=time.monotonic()
for r in rows:
    if time.monotonic()-start>100:break
    b=r['binary_floor'];x=lower(r['table']);m=r.get('upper')
    if x<b or m is not None and x>m:raise AssertionError((r['id'],b,x,m))
    c['cases']+=1;c['raised']+=x>b;c['added']+=m is not None and m>b+1 and m<=x+1
    c['exact_added']+=m is not None and m>b and m<=x
    if x>b:out.append(dict(id=r['id'],table=r['table'],base=b,enhanced=x,upper=m))
    if c['cases']%10==0:print(dict(c),round(time.monotonic()-start,2),flush=True)
    Path(sys.argv[2]).write_text(json.dumps(dict(counts=dict(c),seconds=time.monotonic()-start,improved=out),indent=2)+'\n')
print(dict(c),round(time.monotonic()-start,2),flush=True)
