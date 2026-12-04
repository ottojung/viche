"""Overlapping and multi-signal functional decomposition.
Constructive only: heuristic ranking and bounded native searches;
all witnesses replayed on full truth table."""
import itertools as it,functools,time,json,random,sys
from decomp import DAG,Engine,replay
from general_core import full,compress,active,atomic
from live_search import run
N=6;T=16022358708649481557
def embed(v,indices):return sum((v>>i&1)<<j for i,j in enumerate(indices))
def cofactors(t,A,B,C,c):
 return [sum((t>>(embed(a,A)|embed(b,B)|embed(c,C))&1)<<b for b in range(1<<len(B))) for a in range(1<<len(A))]
def decompositions(t,n):
 # One interface bit can use shared variables. Two bits may compress
 # a >=3-input exclusive block into at most four cofactor classes.
 for nc in range(3):
  for C in it.combinations(range(n),nc):
   rest=tuple(i for i in range(n) if i not in C)
   for na in range(2,len(rest)-1):
    for A in it.combinations(rest,na):
     B=tuple(i for i in rest if i not in A)
     qs=[cofactors(t,A,B,C,c) for c in range(1<<nc)]
     classes=[tuple(dict.fromkeys(q)) for q in qs]
     maxclass=max(map(len,classes))
     if maxclass<2 or maxclass>4:continue
     width=1 if maxclass<=2 else 2
     if na<=width or width+len(B)+nc>5 or na+nc>5:continue
     choices=[]
     for ci,cs in enumerate(classes):
      arr=[]
      for labels in it.permutations(range(1<<width),len(cs)):
       # Global interface translation fixes first class label in first slice.
       if ci==0 and labels[0]!=0:continue
       vals=dict(zip(labels,cs))
       unused=[x for x in range(1<<width) if x not in vals]
       # Unused interface codes are don't-cares; use a present cofactor,
       # constant zero or one to permit inexpensive h implementations.
       fillings=it.product(tuple(dict.fromkeys((*cs,0,full(len(B))))),repeat=len(unused)) if width==2 else [tuple([cs[0]]*len(unused))]
       for fill in fillings:
        hh={**vals,**dict(zip(unused,fill))}
        arr.append((dict(zip(cs,labels)),hh))
      choices.append(arr)
     # Cap high-combinatorial choices deterministically; never claims exclusion.
     if __import__('math').prod(map(len,choices))>20000:continue
     for selected in it.product(*choices):
      gs=[0]*width;h=0
      for c,((label,hh),q) in enumerate(zip(selected,qs)):
       for a,value in enumerate(q):
        for j in range(width):gs[j]|=((label[value]>>j)&1)<<(a|(c<<na))
       for r in range(1<<width):
        for b in range(1<<len(B)):
         h|=((hh[r]>>b)&1)<<(r|(b<<width)|(c<<(width+len(B))))
      if any(g in (0,full(na+nc)) for g in gs):continue
      if any(j not in active(h,width+len(B)+nc) for j in range(width)):continue
      # Verify reconstructed decomposition independently on every input.
      for x in range(1<<n):
       a=sum((x>>i&1)<<j for j,i in enumerate(A));b=sum((x>>i&1)<<j for j,i in enumerate(B));c=sum((x>>i&1)<<j for j,i in enumerate(C))
       z=sum((g>>(a|(c<<na))&1)<<j for j,g in enumerate(gs))
       assert (h>>(z|(b<<width)|(c<<(width+len(B))))&1)==(t>>x&1)
      yield A,B,C,tuple(gs),h
def main():
 secs=float(sys.argv[1]);E=Engine();Bnd=E.B;st=time.monotonic()
 rows=[];seen=set()
 for A,B,C,gs,h in decompositions(T,N):
  # Same functional components with different arbitrary unused labels may
  # duplicate after compression; don't duplicate complete tuples.
  row=(A,B,C,gs,h)
  if row in seen:continue
  seen.add(row)
  ng=len(A)+len(C);nh=len(gs)+len(B)+len(C)
  costs=[Bnd.solve(g,ng,1)[0] for g in gs]+[Bnd.solve(h,nh,1)[0]]
  rows.append((sum(costs),max(costs),row))
 rows.sort()
 print('decompositions',len(rows),'best estimates',[x[:2] for x in rows[:10]],flush=True)
 best=None;trials=0;success=0;cache={}
 @functools.lru_cache(None)
 def get(t,n):
  z,m,ids=compress(t,n)
  if not m:return None
  lo=Bnd.solve(z,m,1)[0]
  if m==1:return z,m,ids,[]
  for k in range(lo,min(lo+3,12)):
   a=run(z,m,k,seconds=2.5 if m==5 else 1,cap=2000000)
   if a['status']=='found':return z,m,ids,a['steps']
  return None
 def lift(D,t,n,inputs):
  q=get(t,n)
  if q is None:raise ValueError('missing component')
  z,m,ids,steps=q
  return D.lift(m,z,steps,[inputs[i] for i in ids])
 for score,mx,row in rows:
  if time.monotonic()-st>=secs:break
  A,B,C,gs,h=row;trials+=1
  try:
   D=DAG(N)
   G=[lift(D,g,len(A)+len(C),[(j,0) for j in A+C]) for g in gs]
   out=lift(D,h,len(G)+len(B)+len(C),G+[(j,0) for j in B+C])
   assert D.val(out)==T
   g,o,nots=D.phase(out);assert replay(N,T,g,o);success+=1
   if best is None or len(g)<best['size']:
    best=dict(size=len(g),nots=nots,A=A,B=B,C=C,interfaces=gs,h=h,witness=[g,o],score=score)
    print('new',best['size'],'parts',A,B,C,'interface',len(gs),'trials',trials,flush=True)
    atomic('interface-results.json',dict(best=best,attempts=trials,success=success,total=len(rows)))
    if len(g)<=13:break
  except ValueError:continue
  if trials%20==0:print('progress',trials,success,round(time.monotonic()-st,1),flush=True)
 atomic('interface-results.json',dict(best=best,attempts=trials,success=success,total=len(rows)))
 print('FINAL',trials,success,None if best is None else best['size'],flush=True)
if __name__=='__main__':main()
