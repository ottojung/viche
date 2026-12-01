"""Lossless exact-key certificate encoding for monotone live-state exclusions."""
import struct,collections,hashlib
from pathlib import Path
def encode(rows,n,m,t,k):
 rows=set(rows);full=(1<<(n*m))-1
 vals=sorted({v for b,l,*a in rows for v in a})
 if not 1<=len(vals)<=4096:raise ValueError('dictionary limit')
 ix={v:i for i,v in enumerate(vals)};groups=collections.defaultdict(list)
 for b,l,*a in rows:
  if not (0<=b<=k and 1<=l<=min(12,b+1) and len(a)==l and a==sorted(set(a)) and all(0<v<full for v in a)):raise ValueError('state')
  key=0
  for v in a:key=key*len(vals)+ix[v]
  if key>=1<<126:raise ValueError('key overflow')
  groups[b,l].append(key)
 out=bytearray(struct.pack('<4sBBQHHH',b'MC01',n,m,t,k,len(vals),len(groups)))
 for v in vals:out+=struct.pack('<Q',v)
 for (b,l),keys in sorted(groups.items()):
  prev=0;a=bytearray()
  for v in sorted(keys):
   d=v-prev;prev=v
   while d>=128:a.append(128|(d&127));d>>=7
   a.append(d)
  out+=struct.pack('<BBBII',b,0,l,len(keys),len(a));out+=a
 return bytes(out),dict(states=len(rows),dictionary=len(vals),groups=len(groups),bytes=len(out),sha256=hashlib.sha256(out).hexdigest())
def load(p):return [tuple(map(int,l.split())) for l in Path(p).read_text().splitlines()]
