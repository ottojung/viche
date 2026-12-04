"""Numerical goal-directed search, no claim, compilation, or publication."""
import itertools,collections,json,time,sys,functools
from general_bounds import Bounds,decreases
from general_core import full,active,compress,cofactor,orbit,atomic
from targeted import norm
from live_search import run
from decomp import Engine
def main():
 E=Engine();B=E.B;rows=json.load(open('decomp-results.json'));known=json.load(open('targeted.json'));upper={};out=[];plans=[];cache={}
 def canonical(t,n):
  n,t=norm(t,n)
  if (n,t) not in cache:
   s=orbit(t,n);c=min(s)
   for z in s:
    _,q=norm(z,n);cache[n,q]=(n,c)
  return cache[n,t]
 def lower(t,n):return B.solve(t,n,1)[0]
 def key(t,n,b):return (*canonical(t,n),b)
 def update(n,t,b):
  for q in orbit(t,n):
   m,z=norm(q,n);B.extra[m,z]=max(B.extra.get((m,z),0),b)
  B.solve.cache_clear()
 def requests(r):
  t=r['table'];goal=min(r['upper'],r.get('size',r['upper']))-decreases(t,6)[1]
  if lower(t,6)>=goal:return []
  R={(i,c):cofactor(t,6,i,c) for i in range(6) for c in (0,1)}
  b={ic:lower(q,5) for ic,q in R.items() if q not in (0,full(5))}
  choices=[]
  def need(ic,k):
   if ic not in b:return None
   if b[ic]>=k:return ()
   n,z=canonical(R[ic],5)
   if n<5:return None
   if upper.get((n,z),99)<k:return None
   return ((n,z,k),)
  def merge(*ls):
   if any(l is None for l in ls):return None
   d={}
   for l in ls:
    for n,t,k in l:d[n,t]=max(d.get((n,t),0),k)
   return tuple(sorted((n,t,k) for (n,t),k in d.items()))
  for ic in b:
   a=need(ic,goal-1)
   if a is not None:choices.append(('one',a))
  for i in range(6):
   a=merge(need((i,0),goal-2),need((i,1),goal-2))
   if a is not None:choices.append(('two',a))
  # For each first effective gate, either direction of elimination and
  # either variable cofactor can establish the target. Greedy minimum
  # incremental set cover is only an ordering heuristic.
  cases=[]
  for i,j in itertools.combinations(range(6),2):
   for s,u in itertools.product((0,1),repeat=2):
    opts=[]
    for a,z,p,q in ((i,j,s,u),(j,i,u,s)):
     if a-int(z<a) not in active(R[z,1-q],5):continue
     for c in (0,1):
      x=need((a,c),goal-(3 if c!=p else 2))
      if x is not None:opts.append(x)
    if not opts:break
    if () not in opts:cases.append(opts)
   else:continue
   break
  else:
   pending=cases[:];chosen=()
   while pending:
    candidates={o for c in pending for o in c}
    def covers(a,c):
     d={(n,t):k for n,t,k in a}
     return any(all(d.get((n,t),0)>=k for n,t,k in o) for o in c)
    def score(a):
     q=merge(chosen,a)
     gain=sum(covers(q,c) for c in pending)
     cost=sum(max(0,k-lower(t,n))**2*(1+.5*max(0,k-9)) for n,t,k in q)
     return gain/(1+cost),gain,-cost
    a=max(candidates,key=score);chosen=merge(chosen,a);pending=[c for c in pending if not covers(chosen,c)]
   choices.append(('three',chosen))
  def cost(a):
   return sum(1+max(0,k-lower(t,n))**2+3*max(0,k-9) for n,t,k in a[1])
  return sorted(set(choices),key=lambda a:(cost(a),len(a[1]),a))
 # Canonicalize only for a small promising subset. Repeat after each new exclusion.
 selected=sorted(rows,key=lambda r:(min(r['upper'],r.get('size',99))-r['lower'],r['id']))[:28]
 for r in selected:
  p=requests(r)
  plans.append(dict(id=r['id'],table=r['table'],plans=p[:3]))
  print('plan',r['id'],[(mode,len(req),[k for n,t,k in req]) for mode,req in p[:3]],flush=True)
 atomic('residual-plans.json',plans)
 # Restrict to a reasonable native search budget per candidate.
 score=collections.Counter()
 for r in plans:
  for j,(mode,req) in enumerate(r['plans']):
   for n,t,k in req:
    if k<=11:score[n,t,k]+=4/(1+j)/(1+len(req))
 end=time.monotonic()+420
 for (n,t,k),priority in sorted(score.items(),key=lambda x:(-x[1],x[0][2],x[0])):
  if time.monotonic()>=end:break
  if lower(t,n)>=k or upper.get((n,t),99)<k:continue
  a=run(t,n,k-1,seconds=12,cap=3000000)
  q=dict(n=n,table=t,bound_tested=k-1,priority=priority,**a)
  out.append(q);print('screen',n,hex(t),k-1,a['status'],round(a['seconds'],2),flush=True)
  if a['status']=='none':update(n,t,k)
  elif a['status']=='found':upper[n,t]=min(upper.get((n,t),99),k-1)
  atomic('goal-residuals.json',out)
 final=[]
 for r in rows:
  l=lower(r['table'],6)+decreases(r['table'],6)[1];u=min(r['upper'],r.get('size',r['upper']))
  assert l<=u,(r,l,u)
  final.append(dict(id=r['id'],table=r['table'],previous=r['lower'],lower=l,upper=u))
 atomic('goal-bounds.json',final)
 print('SUMMARY',len(out),collections.Counter(r['status'] for r in out),'improved',sum(r['lower']>r['previous'] for r in final),'closed',sum(r['lower']==r['upper'] for r in final),flush=True)
 print('closed',[r for r in final if r['lower']==r['upper']],flush=True)
if __name__=='__main__':main()
