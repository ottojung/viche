from decomp import Engine,decomposition,replay
from general_bounds import decreases
from general_core import cofactor,full,atomic
from paid_sat import solve,replay as sat_replay
from live_search import run
import time,json
t=16022358708649481557;E=Engine();B=E.B
d,u,chain=decreases(t,6)
lo=[B.solve(t,6,k)[0] for k in range(3)]
res=dict(table=t,not_floor=u,chain=chain,decreases=d,binary_floors=lo,hub_upper=14)
print('initial',res,'decomp',len(list(decomposition(t,6))),flush=True)
# Test selected cofactors at the current lower boundary, then propagate.
rs=[]
for i,c in [(i,c) for i in range(6) for c in (0,1)]:
 q=cofactor(t,6,i,c);b=B.solve(q,5,1)[0]
 rs.append((b,i,c,q))
rs.sort(reverse=True)
for b,i,c,q in rs:
 a=run(q,5,b,seconds=10,cap=3000000)
 print('residual',b,i,c,q,a['status'],flush=True)
 res.setdefault('residuals',[]).append(dict(i=i,c=c,table=q,budget=b,**a))
 if a['status']=='none':
  from general_core import orbit
  from targeted import norm
  for z in orbit(q,5):
   n,z=norm(z,5);B.extra[n,z]=max(B.extra.get((n,z),0),b+1)
  B.solve.cache_clear()
 res['updated_binary']=B.solve(t,6,1)[0]
 atomic('held-results.json',res)
for k in range(14,max(12,res['updated_binary']+u)-1,-1):
 for nu in (u,u+1):
  if nu>k:continue
  a=solve(t,6,k,not_count=nu,seconds=55,seed=123+nu)
  print('sat',k,nu,a['status'],flush=True)
  if a['status']=='witness':assert sat_replay(6,a['gates'])==t
  res.setdefault('sat',[]).append(dict(k=k,not_count=nu,**a));atomic('held-results.json',res)
  if a['status']=='witness':break
print('FINAL',res['updated_binary'],u,flush=True)
