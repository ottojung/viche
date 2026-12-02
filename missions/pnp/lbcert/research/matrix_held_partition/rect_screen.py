"""Bounded rectangular core search for the locally held exact values."""
import json,sys,itertools,concurrent.futures,time,subprocess
from pathlib import Path
S=Path(__file__).resolve().parent; CORE=S.parent/'matrix_core_elimination';sys.path.insert(0,str(CORE))
from core_library import mandatory,lower,catalogue
from missions.pnp.lbcert.generators.promise import gen as p
from functools import lru_cache
ROWS=[(x['id'],x['table'],x['lower']) for x in json.loads((S/'held-2052-transfer.json').read_text())]
TARGETS={'L-meta-124462':15,'L-meta-124207':16,'L-meta-124516':18,'L-meta-124461':17}
_,IDX=catalogue()
LB={x['table']:x['lower'] for x in json.loads((CORE/'core-complete.json').read_text())}
def minor(t,n,rr,cc):
 return sum((t>>(i*n+j)&1)<<(a*len(cc)+b) for a,i in enumerate(rr) for b,j in enumerate(cc))
@lru_cache(maxsize=8192)
def corefloor(t,n,m):
 mr,mc=mandatory(t,n,m);lb=lower(t,n,m)
 for rr in itertools.combinations(range(n),4):
  for cc in itertools.combinations(range(m),4):
   z=minor(t,m,rr,cc)
   if not 0<z<65535:continue
   lb=max(lb,LB[IDX[z]]+len(set(mr)-set(rr))+len(set(mc)-set(cc)))
 return lb
def run(t,n,m,k,cap=1800000,seconds=45):
 st=time.monotonic()
 try:q=subprocess.run(['./mono_critical'],input=f'{n} {m} {k} {cap} {t}\n',capture_output=True,text=True,check=True,timeout=seconds).stdout.splitlines()[0].split()
 except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-st)
 return dict(status=q[0],nodes=int(q[1]),hits=int(q[2]),starts=int(q[3]),seconds=time.monotonic()-st)
def cases(g,t,lb):
 mr,mc=mandatory(t,6,6);want=TARGETS[g];pool={}
 # Rectangular and square cores: remove up to three selectors.
 for n,m in ((4,5),(5,4),(5,5),(4,6),(6,4)):
  for rr in itertools.combinations(range(6),n):
   for cc in itertools.combinations(range(6),m):
    z=minor(t,6,rr,cc)
    if not 0<z<(1<<(n*m))-1:continue
    d=len(set(mr)-set(rr))+len(set(mc)-set(cc));k=want-1-d
    # Canonical row/column permutation; no transpose assumption needed.
    c=p.canonical('matrix',n,m,z)[0]
    key=n,m,c,k
    if key in pool:continue
    b=corefloor(c,n,m)
    pool[key]=dict(id=g,table=t,n=n,m=m,core=z,canonical=c,k=k,saved=d,floor=b,rows=rr,cols=cc)
 return sorted(pool.values(),key=lambda x:(x['k']-x['floor'],x['n']*x['m'],x['canonical'].bit_count()))
if __name__=='__main__':
 out=[];plans=[]
 for g,t,lb in ROWS:
  cs=cases(g,t,lb);plans.extend(cs[:12])
  print(g,len(cs),'best',[(q['n'],q['m'],q['k'],q['floor']) for q in cs[:5]],flush=True)
 Path('plans.json').write_text(json.dumps(plans,indent=2)+'\n')
 # Interleave the two most promising held targets, then the others.
 plans.sort(key=lambda x:(x['k']-x['floor'],x['n']*x['m']))
 def item(x):
  a=run(x['canonical'],x['n'],x['m'],x['k']);return dict(x,**a)
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
  for a in ex.map(item,plans):
   out.append(a);print(a['id'],a['n'],a['m'],a['k'],a['floor'],a['status'],a.get('nodes'),flush=True)
   Path('rect-results.json').write_text(json.dumps(out,indent=2)+'\n')
 print('done',len(out),flush=True)
