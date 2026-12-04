"""Exact Davis-Putnam elimination and backwards proof-cone audit.
Only ordinary resolution (subset of Res(XOR)); no formal receipt."""
import itertools as it,random,time,json
from pathlib import Path
N=10;MASK=(1<<N)-1
def neg(x):return ((x&MASK)<<N)|(x>>N)
def lit(v,b):return 1<<(v+N*b)
A=sorted({sum(lit(2*i+b,(h>>b)&1)+lit(2*j+b,(h>>b)&1) for b in range(2)) for i,j in it.combinations(range(5),2) for h in range(4)})
assert len(A)==40
def cone(g,par):
 seen=set();stack=[g]
 while stack:
  z=stack.pop()
  if z in seen:continue
  seen.add(z);stack.extend(par[z])
 return seen
def check(proof):
 old=set()
 for c,ps in proof:
  if not ps:assert c in A
  else:
   a,b=ps;assert a in old and b in old
   assert any(c==((a^q)|(b^neg(q))) for q in (1<<i for i in range(2*N)) if a&q and b&neg(q))
  old.add(c)
 assert 0 in old
def run(order,rng):
 active=set(A);par={a:() for a in A};cost={a:1 for a in A}
 for v in order:
  x=lit(v,0);y=lit(v,1)
  p=[a for a in active if a&x];q=[a for a in active if a&y]
  active.difference_update(p);active.difference_update(q)
  pairs=[(a,b) for a in p for b in q];rng.shuffle(pairs)
  cands={}
  for a,b in pairs:
   c=(a^x)|(b^y)
   if c&neg(c):continue
   if c in active:continue
   z=cost[a]+cost[b]+1
   if c not in cands or z<cands[c][0]:cands[c]=(z,a,b)
  for c,(z,a,b) in sorted(cands.items(),key=lambda t:(t[0].bit_count(),t[1][0])):
   if any(c&d==d for d in active):continue
   active={d for d in active if c&d!=c}
   active.add(c)
   if c not in par:par[c]=(a,b);cost[c]=z
   if c==0:
    seen=cone(0,par);proof=[(c,ps) for c,ps in par.items() if c in seen];check(proof);return proof
 raise AssertionError('not refuted')
def main():
 rng=random.Random(231456);st=time.monotonic();best=100000;trials=0
 while time.monotonic()-st<100:
  order=list(range(N));rng.shuffle(order);g=run(order,rng);trials+=1
  if len(g)<best:
   best=len(g);Path('eliminate-best.json').write_text(json.dumps(dict(order=order,proof=g,size=best),indent=2)+'\n');print('best',best,'trial',trials,flush=True)
 print('FINAL',trials,best,flush=True)
if __name__=='__main__':main()
