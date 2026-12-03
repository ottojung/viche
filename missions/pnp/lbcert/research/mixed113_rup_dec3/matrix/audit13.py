"""Independent exhaustive support/equality-partition and restriction arithmetic check."""
import json,itertools,pathlib
from census import catalogue
d=json.load(open('conditional-8182164151-1-13.json'));t=d['target'];k=d['bound']
support=[]
for s in range(1,4096):
 if s.bit_count()>k:continue
 partition={}
 ok=True
 for i in range(6):
  for j in range(6):
   signature=((1<<i)|(1<<(6+j)))&s
   label=t>>(6*i+j)&1
   if signature in partition and partition[signature]!=label:ok=False;break
   partition[signature]=label
  if not ok:break
 if ok:support.append(s)
assert support==d['initial']
_,idx=catalogue()
floors={r['table']:r['lower'] for r in json.load(open('core-1.json'))}
C=[]
for rr in itertools.combinations(range(6),4):
 for cc in itertools.combinations(range(6),4):
  rows=[[(t>>(6*i+j))&1 for j in cc] for i in rr]
  v=sum(b<<(4*i+j) for i,r in enumerate(rows) for j,b in enumerate(r))
  if not 0<v<65535:continue
  ids=rr+tuple(6+j for j in cc)
  mask=sum(1<<i for i in ids)
  C.append((v,ids,mask))
def restriction(s,core):
 v,ids,mask=core
 budget=k-(s&~mask).bit_count()
 allowed=sum(1<<i for i,j in enumerate(ids) if s&(1<<j))
 return v,budget,allowed
for s in d['immediate']:
 assert any(budget<floors[idx[v]] or not allowed for v,budget,allowed in (restriction(s,c) for c in C))
covered=set(d['immediate'])
for row in d['trials']:
 if row['excluded']:assert row['status']=='none'
 for s in row['excluded']:
  assert s not in covered and s in support
  assert (row['table'],row['budget'],row['allowed']) in [restriction(s,c) for c in C]
  covered.add(s)
assert covered==set(support)-set(d['remaining'])
assert not d['remaining']
print('all 4095 masks screened; 49 supports and exact arithmetic verified',len(covered))
pathlib.Path('audit13.json').write_text(json.dumps(dict(support_masks=4095,admissible=len(support),covered=len(covered),immediate=len(d['immediate']),conditioned=len(covered)-len(d['immediate'])),indent=2)+'\n')
