import json,time,subprocess
from pathlib import Path
from joint_sat import IN,F,replay
T=1981;G=F^T
D=json.load(open('banks6.json'));banks={}
for r in D:
 k=tuple(v for v in r['bank'] if v&T and v&G!=G)
 banks.setdefault(k,r)
out=[]
for b,r in banks.items():
 a=IN+list(b);st=time.monotonic()
 q=' '.join(map(str,[4,4,9,5000000,T,len(a),*a]))+'\n'
 try:
  s=subprocess.run(['./free_bank'],input=q,text=True,capture_output=True,check=True,timeout=90)
  lines=s.stdout.splitlines();res=dict(free=b,status=lines[0].split()[0],counters=lines[0],path=lines[1:],seconds=time.monotonic()-st)
  if res['status']=='found':
   g=[tuple(x) for x in r['gates']];w=IN[:]
   for op,x,y in g:w.append(w[x]&w[y] if op=='and' else w[x]|w[y])
   for l in lines[1:]:
    op,x,y,v=map(int,l.split());g.append(('and' if op==0 else 'or',w.index(x),w.index(y)));w.append(v)
   o=[w.index(T),r['output']];replay(g,o,T);assert len(g)<=15
   res.update(gates=g,outputs=o)
 except subprocess.TimeoutExpired:res=dict(free=b,status='timeout',seconds=time.monotonic()-st)
 print(res,flush=True);out.append(res);Path('residual6.json').write_text(json.dumps(out,indent=2)+'\n')
