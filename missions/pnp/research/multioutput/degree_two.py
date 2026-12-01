"""Finite census for the degree-two gate-elimination claim L-meta-18723.
Numerical evidence only: exact small microcircuit sizes use independently
screened binary lower bounds. Larger floors are recurrence outputs.
"""
import argparse,collections,itertools,json,time
from pathlib import Path
from missions.pnp.lbcert.research.microcircuits import library as micro
from missions.pnp.lbcert.research.residual6 import library as six
from missions.pnp.lbcert.generators.gateelim import bounds,cover

def graph(n,mask):
 edges=[(0,1),(0,2)];es=list(itertools.combinations(range(1,n),2))
 return edges+[e for i,e in enumerate(es) if mask>>i&1]

def admissible(n,es):
 if not any(a>=3 and b>=3 for a,b in es):return False
 adj=[0]*n
 for a,b in es:adj[a]|=1<<b;adj[b]|=1<<a
 return all((adj[i]&adj[j]).bit_count()<2 for i,j in itertools.combinations(range(n),2))

def reps(n):
 es=list(itertools.combinations(range(1,n),2));idx={e:i for i,e in enumerate(es)}
 perms=[(0,)+a+b for a in ((1,2),(2,1)) for b in itertools.permutations(range(3,n))]
 seen=set()
 for m in range(1<<len(es)):
  if m in seen:continue
  g=graph(n,m)
  if not admissible(n,g):continue
  orb={sum(1<<idx[tuple(sorted((p[a],p[b])))] for a,b in g if a!=0) for p in perms}
  seen|=orb
  yield m,len(orb),g

def terms(es):
 return bounds.normalize((1<<a)|(1<<b) for a,b in es)

def table(f):
 vs=bounds.indices(bounds.active(f));n=len(vs)
 fs=[sum(1<<j for j,i in enumerate(vs) if t>>i&1) for t in f]
 return n,sum(1<<x for x in range(1<<n) if any(x&t==t for t in fs))

def star(f):
 # A monotone DNF with singleton terms and edge terms.
 if not f or f==(0,):return 1
 single=[x for x in f if x.bit_count()==1];edges=[tuple(bounds.indices(x)) for x in f if x.bit_count()==2]
 if not edges:return max(0,len(single)-1)
 vs=bounds.indices(bounds.active(f));m=min(k for k in range(len(vs)+1) if any(all(a in s or b in s for a,b in edges) for s in itertools.combinations(vs,k)))
 return len(edges)+m-1+len(single)

def interval(f,lib):
 n,t=table(f)
 if n==0:return 0,1
 if n<=5:
  rows,index,_=micro.load();i,_=index[f'{n}:{t}'];k=rows[i]['upper']
  return k,k
 return lib.lower(f)[0],star(f)

def run(n,seconds,out):
 lib=six.default();start=time.monotonic();rows=[]
 for m,s,g in reps(n):
  f=terms(g);a=bounds.rest(f,0,False);b=bounds.rest(f,0,True)
  L,U=interval(f,lib);L0,U0=interval(a,lib);L1,U1=interval(b,lib)
  goalL=min(L0+3,L1+4);goalU=min(U0+3,U1+4)
  verdict='holds' if L>=goalU else 'counterexample' if U<goalL else 'unresolved'
  row=dict(mask=m,orbit=s,edges=g,lower=L,upper=U,zero=[L0,U0],one=[L1,U1],threshold=[goalL,goalU],status=verdict)
  if verdict=='unresolved':
   # Actual star witness may be improved through general monotone bicliques.
   w=cover.greedy(n,g,cover.build_best,trials=24)
   if w:U=min(U,len(w));row['upper']=U
   if U<goalL:row['status']='counterexample'
  rows.append(row)
  if len(rows)%25==0:
   print('progress',n,len(rows),collections.Counter(x['status'] for x in rows),flush=True)
  if time.monotonic()-start>=seconds:break
 result=dict(n=n,rows=rows,classes=len(rows),labelled=sum(r['orbit'] for r in rows),seconds=time.monotonic()-start,counts=dict(collections.Counter(r['status'] for r in rows)))
 out.write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items() if k!='rows'},flush=True)
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('n',type=int,choices=(5,6,7));p.add_argument('out',type=Path);p.add_argument('--seconds',type=float,default=240);a=p.parse_args();run(a.n,a.seconds,a.out)
