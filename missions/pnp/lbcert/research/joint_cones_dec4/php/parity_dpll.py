"""Constructive resolution over F2 with explicit semantic weakening.
Linear clauses stored as equations FALSE on their forbidden affine flat.
Independent proof replay uses Gaussian elimination, not search bitsets.
Search uses 1024 assignment bitsets for BPHP(5,2).
No formal proof receipt."""
from itertools import combinations
from pathlib import Path
import random, json, time, sys
N=10; V=1<<N; F=(1<<V)-1
# Augmented rows: low N bits are linear form; high bit RHS of falsification.
def canon(rs):
 b={}
 for r in rs:
  while r&(V-1):
   p=(r&(V-1)).bit_length()-1
   if p in b:r^=b[p]
   else:
    b[p]=r;break
  else:
   if r:return None
 for i in sorted(b):
  for j in b:
   if j>i and b[j]>>i&1:b[j]^=b[i]
 return tuple(b[p] for p in sorted(b,reverse=True))
def reduce(r,bs):
 for q in bs:
  p=(q&(V-1)).bit_length()-1
  if r>>p&1:r^=q
 return r
def implies(rs,q):
 bs=canon(rs)
 return bs is None or all(reduce(x,bs)==0 for x in q)
def bphp():
 return [tuple(sorted((1<<(2*i+k))|(((h>>k)&1)*V) for i in (a,b) for k in range(2))) for a,b in combinations(range(5),2) for h in range(4)]
AX=set(bphp())
P=[0]*V
P[0]=0
for i in range(N):
 P[1<<i]=sum(((1<<(1<<i))-1)<<(j+(1<<i)) for j in range(0,V,2<<i))
for i in range(1,V):
 if i&(i-1):
  x=i&-i;P[i]=P[x]^P[i^x]
def sat(r):
 a,b=r&(V-1),r>>N
 return P[a] if b else F^P[a]
def flat(rs):
 a=F
 for r in rs:a&=sat(r)
 return a
def audit(proof):
 clauses=[]
 for i,(c,why) in enumerate(proof):
  c=tuple(c);assert len(c)==len(set(c))
  if why[0]=='ax':assert c in AX
  elif why[0]=='wk':
   j=why[1];assert 0<=j<i and implies(c,clauses[j])
  elif why[0]=='rs':
   j,k,f=why[1:];assert 0<=j<i and 0<=k<i
   A,B=set(clauses[j]),set(clauses[k])
   assert f in A and f^V in B
   assert set(c)==(A-{f})|(B-{f^V})
  else:raise ValueError(why)
  clauses.append(c)
 assert clauses[-1]==()
 return len(clauses)
class Proof:
 def __init__(self,rng,mode):
  self.rng=rng;self.mode=mode;self.c=[];self.why=[];self.m=[];self.ix={};self.flatix={};self.steps=0
  self.ax=list(sorted(AX))
  self.rng.shuffle(self.ax)
  for a in self.ax:self.add(a,('ax',))
 def add(self,c,why):
  c=tuple(sorted(set(c)))
  if c in self.ix:return self.ix[c]
  i=len(self.c);m=flat(c);self.c.append(c);self.why.append(why);self.m.append(m);self.ix[c]=i;self.flatix.setdefault(m,i);return i
 def bestcover(self,S):
  x=[i for i,m in enumerate(self.m) if S&m==S]
  return max(x,key=lambda i:(self.m[i].bit_count(),-i)) if x else None
 def branch(self,S,bs):
  self.steps+=1
  if self.steps>2000:raise RuntimeError('too many branches')
  p=self.bestcover(S)
  if p is not None:return p
  # All pair differences (including XOR of two label bits) + coordinate
  # pivots and random additional linear forms.
  qs=list(range(1,V)) if self.mode==4 else sorted({1<<i for i in range(N)}|{(1<<(2*i+k))^(1<<(2*j+k)) for i,j in combinations(range(5),2) for k in range(2)}|{(3<<(2*i))^(3<<(2*j)) for i,j in combinations(range(5),2)})
  if self.mode in (2,3):qs += self.rng.sample(range(1,V),40)
  # Look at residual intersections with existing known flats.
  # Choose queries maximizing closeness to complete coverage of children.
  masks=[m&S for m in self.m if m&S]
  unique=list(set(masks));unique.sort(key=int.bit_count,reverse=True)
  maximal=[]
  for m in unique:
   if not any(m&t==m for t in maximal):maximal.append(m)
  sz=S.bit_count();best=-1e9;pick=None;seen=set()
  for q in qs:
   A=S&~P[q];B=S&P[q]
   if not A or not B:continue
   if min(A,B) in seen:continue
   seen.add(min(A,B))
   # Mean squared max fractional coverage plus count of fully
   # contained child pieces. Both children always same size.
   v0=max((a&A).bit_count() for a in maximal)
   v1=max((a&B).bit_count() for a in maximal)
   half=sz//2
   complete=(v0==half)+(v1==half)
   score=(v0*v0+v1*v1)/(half*half)+complete*1.5
   if self.mode in (1,3):score+=sum(((a&A).bit_count()**2+(a&B).bit_count()**2)/(half*half) for a in maximal)/max(1,len(maximal))
   score+=self.rng.random()*0.5
   if score>best:best=score;pick=(q,A,B)
  assert pick is not None
  q,A,B=pick
  if self.rng.random()<.5:A,B=B,A;bit=1
  else:bit=0
  f=q|bit*V
  a=self.branch(A,canon((*bs,f)))
  if S&self.m[a]==S:return a
  b=self.branch(B,canon((*bs,f^V)))
  if S&self.m[b]==S:return b
  # Generalize across the split. A child clause false on its
  # branch has rows in span(parent constraints, f). Remove the
  # branch component to make every remaining row valid on parent.
  # Choose an arbitrary basis of the child∩split flat; explicit
  # weakening costs one line unless exact already present.
  def adjust(i,f):
   rows=self.c[i];r=[]
   for e in rows:
    if S&sat(e)==S:r.append(e)
    else:
     assert S&sat(e^f)==S
     r.append(e^f)
   # Preserve coordinate equations when no transformation required.
   z=tuple(sorted({f,*[x for x in r if x]}))
   assert implies(z,rows)
   j=self.add(z,('wk',i))
   return j
  aa,bb=adjust(a,f),adjust(b,f^V)
  c=tuple(sorted((set(self.c[aa])-{f})|(set(self.c[bb])-{f^V})))
  j=self.add(c,('rs',aa,bb,f))
  assert S&self.m[j]==S
  # Optional basis reduction charged as weakening, only if it
  # helps eliminate redundant equations in future steps.
  z=canon(c)
  if self.mode>=2 and len(z)<len(c):j=self.add(z,('wk',j))
  return j
 def run(self):
  k=self.branch(F,())
  assert self.c[k]==()
  seen=set();todo=[k]
  while todo:
   i=todo.pop()
   if i in seen:continue
   seen.add(i);h=self.why[i]
   if h[0]=='wk':todo.append(h[1])
   elif h[0]=='rs':todo.extend(h[1:3])
  order=sorted(seen);mp={i:j for j,i in enumerate(order)};out=[]
  for i in order:
   h=self.why[i]
   if h[0]=='wk':h=('wk',mp[h[1]])
   elif h[0]=='rs':h=('rs',mp[h[1]],mp[h[2]],h[3])
   out.append((self.c[i],h))
  return out
def main():
 st=time.monotonic();rng=random.Random(20261204);best=10000;n=0;seconds=float(sys.argv[1])
 while time.monotonic()-st<seconds:
  mode=rng.randrange(4) if n%5 else 4
  p=Proof(rng,mode);g=p.run();size=audit(g);n+=1
  if size<best:
   best=size;Path('parity-best.json').write_text(json.dumps(dict(size=size,proof=g,trials=n,mode=mode),indent=2)+'\n')
   print('best',size,'mode',mode,'trials',n,'wk',sum(h[0]=='wk' for c,h in g),'rs',sum(h[0]=='rs' for c,h in g),'seconds',round(time.monotonic()-st,2),flush=True)
  if best<=127:break
 print('FINAL',n,best,flush=True)
if __name__=='__main__':main()
