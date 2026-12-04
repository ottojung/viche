"""Necessary weighted leading forms of the local residual ideal.
Exact row elimination, and finite residue search. Research only."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json
D=json.load(open('weighted112.json'));P=[{tuple(k):F(v) for k,v in q} for q in D['residuals']]
def w(k):return k[0]+2*k[1]+3*k[2]
keys=sorted(set().union(*(q.keys() for q in P)),key=lambda k:(w(k),k))
M=[[q.get(k,F(0)) for k in keys]+[F(i==j) for j in range(4)] for i,q in enumerate(P)];r=0
for i in range(len(keys)):
 j=next((j for j in range(r,len(M)) if M[j][i]),None)
 if j is None:continue
 M[r],M[j]=M[j],M[r];v=M[r][i];M[r]=[x/v for x in M[r]]
 for j in range(len(M)):
  if j!=r:
   v=M[j][i];M[j]=[a-v*b for a,b in zip(M[j],M[r])]
 r+=1
 if r==len(M):break
forms=[]
for row in M:
 k=min(w(k) for k,v in zip(keys,row) if v)
 q=[(a,v) for a,v in zip(keys,row) if v and w(a)==k]
 forms.append(q);print('initial weight',k,q)
def mod(v,p):return v.numerator*pow(v.denominator,-1,p)%p
out=[]
for p in (17,19,23,29,31,37,41):
 try:
  forms0=[[(k,mod(v,p)) for k,v in q] for q in forms]
  for row in M:
   for v in row:mod(v,p)
  # Do not rely on a denominator introduced by row reduction:
  # recompute reduction from initial forms modulo p below if needed.
 except ValueError:print('bad denom',p);continue
 survivors=[]
 for r,e,f in product(range(p),repeat=3):
  if any(sum(v*pow(r,k[0],p)*pow(e,k[1],p)*pow(f,k[2],p) for k,v in q)%p for q in forms0):continue
  survivors.append((r,e,f))
 print('prime',p,'survivors',len(survivors),'r=0',sum(r==0 for r,e,f in survivors),'r=1',[(e,f) for r,e,f in survivors if r==1]);out.append(dict(prime=p,survivors=survivors))

Path("initial112.json").write_text(json.dumps(dict(forms=[[[list(k),str(v)] for k,v in q] for q in forms],transform=[[str(v) for v in row[len(keys):]] for row in M],survivors=out),indent=2)+"\n")
