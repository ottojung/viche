"""Exact arithmetic verifier for largest-area <=50 exclusion.
Uses prior checked area and projection inequalities; see PROFILE-BOUND.md.
No floating point, no external solver, no Lean receipt."""
from fractions import Fraction as F
from pathlib import Path
import json,sys
CAP=[0,25,20,16,13,11,10,8,7]
K=17;SCALE=10**6
def shapes(M):
 return [(a,b) for a in range(1,9) for b in range(a,26)
  if 25<=a*b<=M and b<=CAP[a] and (b>8 or a<=CAP[b]) and b>=30-5*a]
def loss(n,d):
 assert n>=1 and 0<=d<=25*(n-1)
 if n==1:return F(0)
 q,r=divmod(d,n-1);u=q*(n-1)**2+r*r
 num=125*u-5*d*d
 assert num>=0
 return F(num,(25+d)**2+num)
def enumerate_profiles(M):
 S=shapes(M);W=sorted({w for a,b in S for w in (a,b)});delta=K*M-845
 cost={w:min(M-a*b for a,b in S if w in (a,b)) for w in W}
 def gen(i,n,sw,df,ns):
  if i==len(W):
   if sw>=25 and n:yield tuple(ns),n,sw-25
   return
  w=W[i];c=cost[w]
  hi=min(K-n,(K*M-775+25-sw)//w,((delta-df)//c) if c else K)
  for k in range(hi+1):
   yield from gen(i+1,n+k,sw+k*w,df+k*c,ns+[k])
 return S,W,gen(0,0,0,0,[])
def ceil(x):return -(-x.numerator//x.denominator)
def verify(M,c,beta):
 S,W,profiles=enumerate_profiles(M);assert len(c)==len(W) and beta>=0
 b=None;n=0;worst=None
 for counts,deg,d in profiles:
  v=ceil(SCALE*loss(deg,d))-sum(a*b for a,b in zip(c,counts))
  if b is None or v>b:b=v;worst=(counts,deg,d)
  n+=1
 a=max(x*c[W.index(y)]+y*c[W.index(x)]+beta*x*y for x,y in S)
 bound=62*b+17*a-845*beta
 print('M',M,'profiles',n,'dual',b,a,beta,'bound',bound,'scale',SCALE,'target',28*SCALE,flush=True)
 # Exact replay of both constraint families, independent of LP solver.
 for counts,deg,d in enumerate_profiles(M)[2]:
  assert F(b+sum(a*b for a,b in zip(c,counts)),SCALE)>=loss(deg,d)
 for x,y in S:
  assert x*c[W.index(y)]+y*c[W.index(x)]<=a-beta*x*y
 out=dict(M=M,scale=SCALE,shapes=S,widths=W,charges=c,base=b,shape_base=a,beta=beta,
  bound=bound,threshold=28*SCALE,profiles=n,worst=worst,excludes=bound<28*SCALE)
 Path(f'profile-{M}.json').write_text(json.dumps(out,indent=2)+'\n')
 return out
if __name__=='__main__':
 d=verify(50,[917007,876317,506524,648293,696355,928710,1020502,1202879,1891905,1392710,2238854,1716857,2016190,2180858,0,0],359923)
 assert d['excludes']
