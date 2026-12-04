"""Prepare affine-plane orbit catalogue in the working directory."""
import json,collections
import symmetry as s
d=json.load(open('10025.json'));r=d['rows'];nc=d['nc'];rp=[5*(i//5)+(i%5+1)%5 for i in range(25)]
cp=s.automorphism(r,nc,rp);by,reps=s.catalogue(r,nc,s.maximal(r,nc),rp,cp)
long=[m for m,o in by.items() if len(o)==5];fixed=[m for m,o in by.items() if len(o)==1]
assert len(long)==71705 and len(fixed)==30 and len(reps)==120
json.dump(dict(target=(1<<len(reps))-1,long=long,fixed=fixed,orbits={str(m):by[m] for m in by}),open('orbit5-catalog.json','w'))
