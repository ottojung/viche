import json,time,subprocess,sys,itertools
from pathlib import Path
from joint_sat import IN,F
T=1981;G=F^T;k=int(sys.argv[1]);banks=set()
for support in (239,255):
 log=Path(f'live-{support}-{k}.log')
 if not log.exists() or not log.read_text().startswith('COMPLETE'):raise RuntimeError(f'incomplete {support} {k}')
 banks.update(tuple(map(int,l.split())) for l in Path(f'live-{support}-{k}.txt').read_text().splitlines())
perms=[]
for q in itertools.permutations(range(3)):
 rm=list(q)+[3];cm=[0]+[i+1 for i in q];perms.append([4*rm[i//4]+cm[i%4] for i in range(16)])
mp={}
def transform(v):
 if v not in mp:mp[v]=[sum(1<<p[i] for i in range(16) if v>>i&1) for p in perms]
 return mp[v]
def rep(a):
 return min(tuple(sorted(transform(v)[i] for v in a)) for i in range(6))
mixed={tuple(v for v in b if v&T and (v&G)!=G) for b in banks};canon={rep(b) for b in mixed}
maximal=[];covered=set()
for q in sorted(canon,key=lambda q:(-len(q),q)):
 if q in covered:continue
 maximal.append(q)
 for n in range(len(q)+1):
  for s in itertools.combinations(q,n):covered.add(rep(s))
print('G',k,'banks',len(banks),'mixed',len(mixed),'canon',len(canon),'maximal',len(maximal),'max size',max(map(len,maximal)),flush=True)
Path(f'banks-live{k}.json').write_text(json.dumps(dict(k=k,banks=len(banks),mixed=len(mixed),canonical=len(canon),maximal=maximal),indent=2)+'\n')
out=[];budget=15-k
for i,b in enumerate(maximal):
 a=IN+list(b);assert len(a)<=16;st=time.monotonic()
 q=' '.join(map(str,[4,4,budget,2000000,T,len(a),*a]))+'\n'
 try:
  s=subprocess.run(['./free_bank'],input=q,text=True,capture_output=True,check=True,timeout=15)
  lines=s.stdout.splitlines();res=dict(index=i,free=b,status=lines[0].split()[0],counters=lines[0],path=lines[1:],seconds=time.monotonic()-st)
  if res['status']=='found':
   # Find actual original G bank in symmetry orbit. All bank values
   # reconstruct topologically from primary selectors.
   B=next(tuple(sorted(transform(v)[j] for v in z)) for z in banks for j in range(6) if set(b)<=set(transform(v)[j] for v in z))
   w=IN[:];g=[];todo=set(B)
   while todo:
    z=next((('and' if op==0 else 'or',x,y,v) for x,y in itertools.combinations(range(len(w)),2) for op,v in enumerate((w[x]&w[y],w[x]|w[y])) if v in todo),None)
    assert z;op,x,y,v=z;g.append((op,x,y));w.append(v);todo.remove(v)
   for l in lines[1:]:
    op,x,y,v=map(int,l.split());g.append(('and' if op==0 else 'or',w.index(x),w.index(y)));assert v==(x&y if op==0 else x|y);w.append(v)
   assert len(g)<=15 and T in w and G in w
   res.update(gates=g,outputs=[w.index(T),w.index(G)])
 except subprocess.TimeoutExpired:res=dict(index=i,free=b,status='timeout',seconds=time.monotonic()-st)
 out.append(res)
 if i%50==0 or res['status']!='none':print('result',i,res,flush=True)
 if i%20==0 or i+1==len(maximal) or res['status']=='found':Path(f'residual-live{k}.json').write_text(json.dumps(out,indent=2)+'\n')
 if res['status']=='found':break
print('FINAL',len(out),{s:sum(r['status']==s for r in out) for s in set(r['status'] for r in out)},flush=True)
