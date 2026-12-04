"""Exact local polynomial equations for the (1,1,2) residue branch.
Normalize A support sum to 1 and G sum to zero. Rational jets.
No formal receipt."""
from fractions import Fraction as F
from math import factorial
from pathlib import Path
import json
N=9
names=['Ea','Fa','Sb','Eb','Fb','T','R','Ez','Fz']
def conv(a,b,k):return sum(a[i]*b[k-i] for i in range(max(0,k-len(b)+1),min(k,len(a)-1)+1))
def rec(q,m,n):
 m=list(m)
 for i in range(len(m),n):m.append(-sum(q[j]*m[i-j] for j in range(1,len(q))))
 return m
def equations(x):
 ea,fa,sb,eb,fb,T,R,ez,fz=x
 a=[1,-1,ea,-fa];b=[1,-sb,eb,-fb];z=[1,0,ez,-fz]
 A=rec(a,[0,1,T],13);B=rec(b,[0,1,T],13);G=rec(z,[0,0,1],13)
 H=rec([conv(a,b,k) for k in range(7)],[0,0,0,0,1,R],13)
 e=[A[3]-B[3],A[5]-B[5]-(A[4]-B[4])*R]
 A=[v*F(1,factorial(k)) for k,v in enumerate(A)]
 B=[v*F(1,factorial(k)) for k,v in enumerate(B)]
 G=[v*F(1,factorial(k)) for k,v in enumerate(G)]
 H=[v*F(1,factorial(k)) for k,v in enumerate(H)]
 Q=[conv(A,A,k)+conv(A,B,k)+conv(B,B,k) for k in range(15)]
 GG=[conv(G,G,k) for k in range(15)]
 e.extend((conv(H,Q,k)-conv(GG,G,k))*factorial(k) for k in range(7,15))
 return e
class D:
 def __init__(self,a=0,b=0,c=0):self.a=(F(a),F(b),F(c))
 def __add__(self,x):
  if not isinstance(x,D):x=D(x)
  return D(*(a+b for a,b in zip(self.a,x.a)))
 __radd__=__add__
 def __neg__(self):return D(*(-a for a in self.a))
 def __sub__(self,x):return self+-x
 def __rsub__(self,x):return -self+x
 def __mul__(self,x):
  if not isinstance(x,D):x=D(x)
  return D(*(sum(self.a[j]*x.a[i-j] for j in range(i+1)) for i in range(3)))
 __rmul__=__mul__
def evald(d):return [z.a for z in equations([D(0,v) for v in d])]
assert equations([F(0)]*N)==[0]*10
I=[[int(i==j) for i in range(N)] for j in range(N)]
M=list(map(list,zip(*[[z[1] for z in evald(d)] for d in I])))
def reduce(M,n):
 M=[r[:] for r in M];piv=[];r=0
 for i in range(n):
  k=next((j for j in range(r,len(M)) if M[j][i]),None)
  if k is None:continue
  M[r],M[k]=M[k],M[r];z=M[r][i];M[r]=[v/z for v in M[r]]
  for k in range(len(M)):
   if k!=r:
    z=M[k][i];M[k]=[v-z*w for v,w in zip(M[k],M[r])]
  piv.append(i);r+=1
 return r,piv,M
r,piv,R=reduce([v+[F(i==j) for j in range(10)] for i,v in enumerate(M)],N)
free=[i for i in range(N) if i not in piv];K=[]
for i in free:
 d=[F(j==i) for j in range(N)]
 for j,k in enumerate(piv):d[k]=-R[j][i]
 K.append(d)
print('rank',r,'free',[names[i] for i in free], 'kernel',K)
L=[v[N:] for v in R[r:]]
Q=[]
for i,u in enumerate(K):
 for j in range(i,len(K)):
  v=K[j]
  q=[z[2] for z in evald(u if i==j else [x+y for x,y in zip(u,v)])]
  if i!=j:q=[a-b[2]-c[2] for a,b,c in zip(q,evald(u),evald(v))]
  Q.append([sum(x*y for x,y in zip(l,q)) for l in L])
print('projected quadratic',Q)
def mod(x,p):return x.numerator*pow(x.denominator,-1,p)%p
for p in [17,19,23,29,31]:
 try:
  mat=[[mod(x,p) for x in row] for row in M]
  k=0
  for i in range(N):
   j=next((j for j in range(k,len(mat)) if mat[j][i]),None)
   if j is None:continue
   mat[k],mat[j]=mat[j],mat[k];z=pow(mat[k][i],-1,p);mat[k]=[v*z%p for v in mat[k]]
   for j in range(k+1,len(mat)):
    z=mat[j][i];mat[j]=[(a-z*b)%p for a,b in zip(mat[j],mat[k])]
   k+=1
  print('prime',p,'rank',k,'Q',[[mod(v,p) for v in q] for q in Q])
 except ValueError:print('bad denominator',p)
def enc(x):
 if isinstance(x,F):return str(x)
 if isinstance(x,list):return [enc(v) for v in x]
 return x
Path('lift112.json').write_text(json.dumps(dict(names=names,rank=r,jacobian=enc(M),kernel=enc(K),annihilators=enc(L),quadratic=enc(Q)),indent=2)+'\n')
