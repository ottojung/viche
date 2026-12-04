import itertools,json,collections
from pathlib import Path
N=14
E=[(0,7),(0,8),(0,10),(1,7),(1,9),(1,13),(2,8),(2,12),(2,13),(3,7),(3,11),(3,12),(4,10),(4,11),(4,13),(5,9),(5,10),(5,12),(6,8),(6,9),(6,11)]
F=(1<<(1<<N))-1
def masks(n):
 return [sum(1<<x for x in range(1<<n) if x>>i&1) for i in range(n)]
IN=masks(N)
T=0
for a,b in E:T|=IN[a]&IN[b]
def replay(g,o):
 w=IN[:]
 for op,args in g:
  assert len(args)==(1 if op=='n' else 2) and all(0<=x<len(w) for x in args)
  w.append(F^w[args[0]] if op=='n' else w[args[0]]&w[args[1]] if op=='a' else w[args[0]]|w[args[1]])
 assert w[o]==T
 return True
def star(cover,order=None):
 rem=set(E);g=[];terms=[]
 def add(op,a,b):g.append((op,(a,b)));return N+len(g)-1
 for v in cover if order is None else order:
  nb=sorted(b if v==a else a for a,b in rem if v in (a,b))
  if not nb:continue
  u=nb[0]
  for w in nb[1:]:u=add('o',u,w)
  terms.append(add('a',v,u));rem={e for e in rem if v not in e}
 assert not rem
 v=terms[0]
 for u in terms[1:]:v=add('o',v,u)
 assert replay(g,v);return g,v
def main():
 adj=[set() for _ in range(N)]
 for a,b in E:adj[a].add(b);adj[b].add(a)
 assert set(map(len,adj))=={3}
 assert max(len(adj[a]&adj[b]) for a,b in itertools.combinations(range(N),2))==1
 cover=[x for x in range(1<<N) if all(x>>a&1 or x>>b&1 for a,b in E)]
 k=min(x.bit_count() for x in cover);covers=[x for x in cover if x.bit_count()==k]
 rows=[x for x in range(1<<N) if not T>>x&1 and all(T>>(x|1<<i)&1 for i in range(N) if not x>>i&1)]
 print('mincover',k,'covers',covers,'maxfalse',len(rows),'positive minimal',len(E))
 g,o=star(range(7));print('star',len(g))
 Path('graph-controls.json').write_text(json.dumps(dict(edges=E,n=N,min_cover=k,covers=covers,max_false=rows,min_true=[(1<<a)|(1<<b) for a,b in E],witness=[g,o]),indent=2)+'\n')
if __name__=='__main__':main()
