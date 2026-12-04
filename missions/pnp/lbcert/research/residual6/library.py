"""Candidate-only six-input residual extension; each base is re-proved in Lean."""
from functools import lru_cache
from itertools import permutations
from pathlib import Path
import json
from missions.pnp.lbcert.research.residual5 import library as five

HERE=Path(__file__).resolve().parent
b=five.b

class Library(five.Library):
    def __init__(self, rows=None):
        super().__init__()
        base=five.default()
        rows=json.loads((HERE/'screen.json').read_text()) if rows is None else rows
        self.six_count=0
        for row in rows:
            if row.get('status')!='candidate-base' or row['cheap']['status']!='none':continue
            t=row['table'];f=five.terms(t,6);B=row['bound'];p=row['pairs']
            if not five.increasing(t,6) or b.active(f)!=63 or B!=base.lower(f)[0]+1:
                raise ValueError('invalid six-input bound')
            if type(row['nodes'])!=int or not 0<=row['nodes']<=40000:
                raise ValueError('invalid node count')
            if not 1<=len(p)<=120 or any(not(0<=a<64 and 0<=z<64 and t>>a&1 and not(t>>z&1)) for a,z in p):
                raise ValueError('invalid sample')
            r=dict(table=t,terms=f,bound=B,pairs=p,nodes=row['nodes'])
            self.six_count+=1
            for pm in permutations(range(6)):
                key=tuple(sorted(five.remap(x,pm) for x in f))
                old=self.index.get(key)
                if old is None or old[0]['bound']<B:self.index[key]=(r,pm)
    def _find(self,f):
        vs=b.indices(b.active(f))
        if len(vs) not in (5,6):return None
        p=tuple(vs.index(i) if i in vs else 0 for i in range(max(vs)+1))
        hit=self.index.get(tuple(sorted(five.remap(t,p) for t in f)))
        if hit is None:return None
        row,q=hit
        return row,tuple(vs[i] for i in q)

@lru_cache(maxsize=1)
def default():
    return Library()
