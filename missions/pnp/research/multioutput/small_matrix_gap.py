"""Exact small one-hot matrix census: compare monotone and general circuits.
Free constants are an intentional relaxation, charged when witnessing.
No numerical result is a formal lower bound.
"""
import argparse,collections,itertools,json,random,time,threading
from pathlib import Path
from pysat.formula import IDPool
from pysat.card import CardEnc,EncType
from pysat.solvers import Solver

def inputs(n):
 return [((1<<n)-1)<<(i*n) for i in range(n)]+[sum(1<<(i*n+j) for i in range(n)) for j in range(n)]

def orbit(t,n,perms):
 out=set()
 for p in perms:
  for q in perms:
   a=sum((t>>(i*n+j)&1)<<(p[i]*n+q[j]) for i in range(n) for j in range(n))
   out.add(a);out.add(sum((a>>(i*n+j)&1)<<(j*n+i) for i in range(n) for j in range(n)))
 return out

def classes(n):
 unseen=set(range(1<<(n*n)));perms=list(itertools.permutations(range(n)));r=[]
 while unseen:
  a=min(unseen);o=orbit(a,n,perms);r.append((a,len(o)));unseen-=o
 return r

def replay(n,g,o):
 full=(1<<(n*n))-1;v=inputs(n)
 for op,a,b in g:
  assert op in (0,1,2,3,4)
  if op<3:assert 0<=a<len(v) and 0<=b<len(v)
  v.append(v[a]&v[b] if op==0 else v[a]|v[b] if op==1 else full^v[a] if op==2 else 0 if op==3 else full)
 return v[o]

def solve(n,t,k,mono,seconds):
 full=(1<<(n*n))-1;inp=inputs(n)+[0,full];m=len(inp)
 p=IDPool();cs=[];sels=[];ops=[]
 def one(xs):cs.extend(CardEnc.equals(xs,1,vpool=p,encoding=EncType.seqcounter).clauses)
 for j in range(k):
  pairs={ab:p.id() for ab in itertools.combinations_with_replacement(range(m+j),2)}
  sels.append(pairs);one(list(pairs.values()));op=p.id();ops.append(op)
  if not mono:
   for (a,b),z in pairs.items():
    if a==b:cs.append([-z,-op])
 out=[p.id() for _ in range(m+k)];one(out)
 for r in range(n*n):
  vs=[]
  for j,s in enumerate(sels):
   A,B,y=p.id(),p.id(),p.id();o=ops[j];u=p.id();vs.append(y)
   for (a,b),z in s.items():
    if not mono:cs.append([-z,u if a==b else -u])
    for i,h in ((a,A),(b,B)):
     if i<m:cs.append([-z,h if inp[i]>>r&1 else -h])
     else:
      v=vs[i-m];cs.extend([[-z,-h,v],[-z,h,-v]])
   for cl in ((-o,-A,y),(-o,-B,y),(-o,A,B,-y),(o,A,-y),(o,B,-y),(o,-A,-B,y)):
    cs.append(list(cl) if mono else [u,*cl])
   if not mono:cs.extend([[-u,-A,-y],[-u,A,y]])
  want=bool(t>>r&1)
  for i,z in enumerate(out):
   if i<m:
    if bool(inp[i]>>r&1)!=want:cs.append([-z])
   else:cs.append([-z,vs[i-m] if want else -vs[i-m]])
 with Solver(name='glucose4',bootstrap_with=cs) as s:
  timer=threading.Timer(seconds,s.interrupt);timer.start()
  try:ans=s.solve_limited(expect_interrupt=True)
  finally:timer.cancel();s.clear_interrupt()
  if ans is not True:return None,'unsat' if ans is False else 'unknown'
  val={x for x in s.get_model() if x>0};g=[]
  for j,sel in enumerate(sels):
   a,b=next(ab for ab,z in sel.items() if z in val)
   g.append((2 if a==b and not mono else int(ops[j] in val),a,b))
  o=next(i for i,z in enumerate(out) if z in val)
 # Lift free constant inputs to actual gates if used, and remove dead gates.
 gs=[];ids={i:i for i in range(2*n)}
 def emit(i):
  if i in ids:return ids[i]
  if i< m:
   j=2*n+len(gs);gs.append((3 if i==m-2 else 4,0,0))
  else:
   op,a,b=g[i-m];a=emit(a);b=emit(b);j=2*n+len(gs);gs.append((op,a,b))
  ids[i]=j;return j
 j=emit(o);assert replay(n,gs,j)==t
 return (gs,j),'found'

def main():
 p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--n',type=int,choices=(3,4),default=3);p.add_argument('--seconds',type=float,default=420);p.add_argument('--per',type=float,default=3);a=p.parse_args()
 cl=classes(a.n);print('classes',len(cl),'labelled',sum(s for t,s in cl),flush=True);end=time.monotonic()+a.seconds;results=[]
 for t,size in cl:
  row=dict(table=t,orbit=size);r={}
  for mono in (False,True):
   key='mono' if mono else 'general';lower=0;upper=None;witness=None;trials=[]
   for k in range(10):
    left=end-time.monotonic()
    if left<=0:break
    st=time.monotonic();w,s=solve(a.n,t,k,mono,min(a.per,left));trials.append(dict(k=k,status=s,seconds=time.monotonic()-st))
    if s=='unsat':lower=max(lower,k+1)
    if w:
     upper=len(w[0]);witness=w;break
   r[key]=dict(lower=lower,upper=upper,witness=witness,trials=trials)
  row.update(r);results.append(row)
  a.out.write_text(json.dumps(dict(n=a.n,classes=len(cl),results=results),indent=2)+'\n')
  print(t,size,'general',r['general']['lower'],r['general']['upper'],'mono',r['mono']['lower'],r['mono']['upper'],flush=True)
  if time.monotonic()>=end:break
 print('final',len(results),flush=True)
if __name__=='__main__':main()
