"""Exhaustive read-once formula DP: bound the gates in the complement
cone that could be shared with F. No formal proof receipt.
For each mask retain maximum counts by two flags: whether repeated
signal h's subtree is covered by some shareable ancestor, and whether
the formula contains that leaf. The latter is fixed by leaf subset.
"""
import itertools,time,json,random
from functools import lru_cache
from pathlib import Path
from joint_sat import IN,F
T=1981;G=F^T
def shareable(v):
 return bool(v&T) and (v&G)!=G
def dp(leaves,hs=0,verbose=False):
 """leaves are 16-bit masks; hs identifies duplicated h leaves.
 Store (v,flag)->max covered external gate count.
 Every possible formula (distinct leaf occurrences) is considered."""
 n=len(leaves);D=[{} for i in range(1<<n)]
 for i,v in enumerate(leaves):D[1<<i][(v,False)]=0
 for k in range(2,n+1):
  for z in range(1,1<<n):
   if z.bit_count()!=k:continue
   d=D[z];lo=z&-z;a=(z-1)&z
   while a:
    b=z^a
    if b and a&lo:
     for (x,hx),cx in D[a].items():
      for (y,hy),cy in D[b].items():
       for v in (x&y,x|y):
        # constants and redundant nodes are allowed as a safe
        # over-approximation; this cannot omit a legal formula.
        if shareable(v):h=bool(z&hs);c=k-1
        else:h=hx or hy;c=cx+cy
        key=(v,h)
        if c>d.get(key,-1):d[key]=c
    a=(a-1)&z
  if verbose:print('n',n,'width',k,'states',sum(len(D[z]) for z in range(1<<n) if z.bit_count()==k),flush=True)
 return D
def maximal(D,z,v):
 return max((c for (w,h),c in D[z].items() if w==v),default=-1)
def main():
 st=time.monotonic();S=tuple(i for i in range(8) if i!=4)
 # G needs rows0..3, columns1..3. It can omit col0.
 assert len(S)==7
 d=dp([IN[i] for i in S],verbose=True)
 v=maximal(d,127,G);out=dict(g6_share_upper=v,g6_states=sum(map(len,d)))
 print('G6 share upper',v,'seconds',time.monotonic()-st,flush=True)
 a=dp(IN,verbose=True);v=maximal(a,255,G);out.update(g7_full_support_share_upper=v,g7_full_states=sum(map(len,a)))
 print('G7 8 inputs share upper',v,'seconds',time.monotonic()-st,flush=True)
 # G7 with 7 inputs has exactly one repeated source. Contract its
 # read-once shared subtree (possibly a primary input) to h. The
 # remaining formula uses h twice plus every other primary once.
 # A shared tree mask is enumerated exactly by d[subset].
 stats=[];best=-1;checked=0
 for z in range(1,128):
  if z==127:continue
  rem=[IN[S[i]] for i in range(7) if not z>>i&1]
  k=z.bit_count();D={}
  for (v,h),s in d[z].items():D[v]=max(s,D.get(v,-1))
  # Exclude constant repeated signals: in a minimal cone they
  # simplify to remove at least one gate.
  bmax=-1
  for v,s in D.items():
   if not 0<v<F:continue
   leaves=rem+[v,v];hmask=3<<len(rem)
   e=dp(leaves,hmask)
   for (w,covered),c in e[(1<<len(leaves))-1].items():
    if w!=G:continue
    bmax=max(bmax,c+(k-1 if covered else s))
   checked+=1
  best=max(best,bmax);stats.append(dict(subset=z,subtree_size=k,signals=len(D),max_share=bmax))
  if z%8==0:print('repeat subset',z,'checked',checked,'max',best,'seconds',round(time.monotonic()-st,2),flush=True)
  out.update(g7_repeated_share_upper=best,repeated_signals_checked=checked,repeated=stats)
  Path('formula-share.json').write_text(json.dumps(out,indent=2)+'\n')
 print('FINAL',out['g6_share_upper'],out['g7_full_support_share_upper'],best,checked,round(time.monotonic()-st,2),flush=True)
if __name__=='__main__':main()
