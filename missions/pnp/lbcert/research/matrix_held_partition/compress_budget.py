"""Keep only maximal rejected budget for each exact live set.
Soundness is checked independently, including every root and transition.
"""
from pack import encode
from pathlib import Path
import struct,subprocess,json,collections
def decode(raw):
 magic,n,m,t,k,nd,ng=struct.unpack_from('<4sBBQHHH',raw)
 assert magic==b'MC01'
 vals=struct.unpack_from('<'+'Q'*nd,raw,20);i=20+nd*8
 rows=[]
 for _ in range(ng):
  b,u,l,count,size=struct.unpack_from('<BBBII',raw,i);i+=11
  assert not u
  prev=part=shift=0;seen=0
  for c in raw[i:i+size]:
   part|=(c&127)<<shift
   if c&128:shift+=7;continue
   key=prev+part;prev=key;part=shift=0;a=[]
   for _ in range(l):key,v=divmod(key,nd);a.append(vals[v])
   assert key==0 and a==sorted(set(a),reverse=True)
   rows.append((b,l,*reversed(a)));seen+=1
  assert seen==count and not shift
  i+=size
 assert i==len(raw)
 return n,m,t,k,rows
def compress(p):
 raw=p.read_bytes();n,m,t,k,rows=decode(raw);best={}
 for b,*a in rows:best[tuple(a)]=max(b,best.get(tuple(a),-1))
 out,meta=encode([(b,*a) for a,b in best.items()],n,m,t,k)
 name=p.with_suffix('.max.bin');name.write_bytes(out)
 v=subprocess.run(['./verify_max',str(n),str(m),str(t),str(k),str(name)],capture_output=True,text=True,check=True,timeout=60)
 return dict(file=p.name,max_file=name.name,old_states=len(rows),old_bytes=len(raw),**meta,verify=v.stdout.strip())
