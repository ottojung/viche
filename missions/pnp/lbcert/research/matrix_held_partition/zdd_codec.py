"""Lossless zero-suppressed decision diagrams for families of live sets."""
import collections,json,struct,time,zlib,lzma,sys
from pathlib import Path
from compress_budget import decode
from pack import encode
# Node 0 = empty family; 1 = family containing only the empty set.
# (i,lo,hi) denotes lo union {s union {i}: s in hi}.
def make(rows,d,by_length=False):
 ix={v:i for i,v in enumerate(d)}
 gs=collections.defaultdict(list)
 for b,l,*a in rows:
  gs[(b,l if by_length else 0)].append(tuple(sorted(ix[v] for v in a)))
 nodes=[None,None];intern={}
 def node(i,lo,hi):
  if hi==0:return lo
  x=(i,lo,hi)
  r=intern.get(x)
  if r is None:r=len(nodes);nodes.append(x);intern[x]=r
  return r
 # Build a sequence trie; at each level fold the distinct first
 # items in descending order. Sharing identical (i,lo,hi) is exact.
 def rec(xs):
  groups=collections.defaultdict(list);empty=False
  for x in xs:
   if x:groups[x[0]].append(x[1:])
   else:empty=True
  root=int(empty)
  for i,a in sorted(groups.items(),reverse=True):
   root=node(i,root,rec(a))
  return root
 roots=[(b,l,rec(a)) for (b,l),a in sorted(gs.items())]
 return nodes,roots
def expand(nodes,roots,d):
 def visit(i,p):
  if i==0:return
  if i==1:yield p;return
  v,lo,hi=nodes[i]
  yield from visit(lo,p)
  yield from visit(hi,p+(d[v],))
 for b,l,r in roots:
  for a in visit(r,()):
   if l and len(a)!=l:raise ValueError('length')
   yield (b,len(a),*sorted(a))
def varint(x):
 out=bytearray()
 while x>=128:out.append(128|(x&127));x>>=7
 out.append(x);return out
def code(nodes):
 # Topological indices, encode backwards pointer distances.
 data=bytearray()
 for i,(v,lo,hi) in enumerate(nodes[2:],2):
  assert lo<i and hi<i
  data+=varint(v)+varint(i-lo)+varint(i-hi)
 return bytes(data)
def uncode(data,n):
 def take(j):
  x=s=0
  while j<len(data):
   c=data[j];j+=1;x|=(c&127)<<s
   if c<128:return x,j
   s+=7
  raise ValueError('truncated')
 a=[None,None];j=0
 for i in range(2,n):
  v,j=take(j);l,j=take(j);h,j=take(j)
  if not 0<l<=i or not 0<h<=i:raise ValueError('pointer')
  a.append((v,i-l,i-h))
 if j!=len(data):raise ValueError('length')
 return a
if __name__=='__main__':
 # Depth along lo branches can be large; recursion is bounded by
 # dictionary size and every edge decreases the topological ID.
 sys.setrecursionlimit(20000)
 out=[]
 for x in json.load(open('cert-held-results.json')):
  p=Path(x['file']);raw=p.read_bytes();n,m,t,k,rows=decode(raw)
  f=collections.Counter(v for b,l,*a in rows for v in a)
  for order,d in enumerate([sorted(f),sorted(f,key=lambda v:(f[v],v)),sorted(f,key=lambda v:(-f[v],v))]):
   for by_length in (False,True):
    st=time.monotonic();nodes,roots=make(rows,d,by_length);data=code(nodes)
    assert uncode(data,len(nodes))==nodes
    a=dict(file=p.name,order=order,by_length=by_length,nodes=len(nodes)-2,roots=len(roots),raw=len(raw),bytes=len(data),zlib=len(zlib.compress(data,9)),lzma=len(lzma.compress(data)),seconds=time.monotonic()-st)
    if not out or not any(r['file']==p.name for r in out) or a['lzma']<min(r['lzma'] for r in out if r['file']==p.name):
     expanded,meta=encode(expand(nodes,roots,d),n,m,t,k)
     assert expanded==raw
     dest=p.with_suffix('.zdd.json')
     dest.write_text(json.dumps(dict(n=n,m=m,t=t,k=k,dictionary=d,roots=roots,node_count=len(nodes),data=data.hex()),separators=(',',':'))+'\n')
     a['verified_roundtrip']=True
    out.append(a);print(a,flush=True)
    Path('zdd-results.json').write_text(json.dumps(out,indent=2)+'\n')
