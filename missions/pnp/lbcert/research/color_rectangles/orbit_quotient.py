"""Quotient first maximum-size orbit by verified automorphisms."""
import json,itertools
from symmetry import automorphism,orbit,perm_mask,bits
d=json.load(open('10025.json'));rows=d['rows'];nc=d['nc'];nr=d['nr']
rp=[5*(i//5)+(i%5+1)%5 for i in range(nr)]
cp=automorphism(rows,nc,rp)
cells={(i,j) for i in range(nr) for j in range(nc) if not rows[i]>>j&1}
reps=[];index={}
while cells:
 p=min(cells);o=orbit(p,lambda p:(rp[p[0]],cp[p[1]]))
 for q in o:index[q]=len(reps)
 reps.append(p);cells-=o
maps=[]
for name,fn in [('translate-x',lambda x,y:((x+1)%5,y)),('scale-x',lambda x,y:(2*x%5,y)),('scale-y',lambda x,y:(x,2*y%5)),('shear',lambda x,y:(x,(x+y)%5))]:
 p=[5*a+b for i in range(nr) for a,b in [fn(i//5,i%5)]]
 c=automorphism(rows,nc,p)
 if c is None:print('not automorphism',name,flush=True);continue
 perm=[index[p[i],c[j]] for i,j in reps]
 assert sorted(perm)==list(range(len(reps)))
 assert all(index[p[i],c[j]]==perm[h] for (i,j),h in index.items())
 maps.append(perm);print('verified',name,flush=True)
m=json.load(open('triple-masks.json'));lookup={v:i for i,v in enumerate(m)}
todo={v for v in m if 3*v.bit_count()>=len(reps)};first=[]
while todo:
 v=min(todo,key=lookup.get);first.append(lookup[v]);q=[v];seen={v}
 for a in q:
  for p in maps:
   z=perm_mask(a,p)
   assert z in lookup and z.bit_count()==a.bit_count()
   if z not in seen:seen.add(z);q.append(z)
 todo-=seen
print('first representatives',len(first),'of',sum(3*v.bit_count()>=len(reps) for v in m),flush=True)
json.dump(dict(first=first,maps=maps),open('orbit5-quotient.json','w'))
with open('triple-first.txt','w') as f:print(len(first),*first,file=f)
