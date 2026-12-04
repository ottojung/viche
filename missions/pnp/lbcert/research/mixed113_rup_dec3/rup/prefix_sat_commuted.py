"""RUP existence SAT with exact first two symmetry classes, width<=20
only (all non-tautological clauses on 20 variables). No Lean receipt.
Completeness depends on minimal-clause reduction and prefix census."""
import json,sys,time
from pathlib import Path
from sat import Encode,Cadical195
from replay import php,verify
first=json.load(open('first-nontrivial.json'))
commute=json.load(open("commute.json"))
drop={(r["first"],r["second"]) for r in commute["mapping"]}
def clause(r):
 return frozenset([-i-1 for i in range(20) if r['p']>>i&1]+[i+1 for i in range(20) if r['q']>>i&1])
def solve(i,k,secs):
 st=time.monotonic();e=Encode(5,4,k,20);f=clause(first[i]);e.pin(0,f)
 rows=[json.loads(l) for j,l in enumerate(Path(f'second-{i}.jsonl').read_text().splitlines()) if (i,j) not in drop]
 # One selector for each possible second clause. Its exact membership
 # implications are required; no at-most-one selector constraint needed.
 xs=[]
 for j,r in enumerate(rows):
  v=e.v('prefix-second',i,j);xs.append(v);b=clause(r)
  for l in e.lits:e.add(-v,e.c(1,l) if l in b else -e.c(1,l))
 e.add(*xs)
 out=dict(first=i,steps=k,prefixes=len(rows),vars=e.cnf.nv,clauses=len(e.cnf.clauses))
 print('encoded',out,flush=True)
 with Cadical195(bootstrap_with=e.cnf.clauses) as s:
  loops=0
  while time.monotonic()-st<secs:
   s.conf_budget(25000);r=s.solve_limited();loops+=1
   if r is None:continue
   out.update(status='sat' if r else 'solver_unsat',seconds=time.monotonic()-st,loops=loops,stats=s.accum_stats())
   if r:
    model=set(s.get_model());g=[frozenset(l for l in e.lits if e.c(j,l) in model) for j in range(k)]
    assert verify(e.base,g,20)
    out['witness']=[sorted(c) for c in g]
   return out
  return dict(out,status='budget',seconds=time.monotonic()-st,loops=loops,stats=s.accum_stats())
out=[]
for i in ([int(sys.argv[2])] if len(sys.argv)>2 else [0,4,2,5,1,3,6,7,8]):
 r=solve(i,12,float(sys.argv[1]));out.append(r);print('RESULT',r,flush=True)
 Path('prefix-sat-commuted.json').write_text(json.dumps(out,indent=2)+'\n')
 if r['status']=='sat':break
