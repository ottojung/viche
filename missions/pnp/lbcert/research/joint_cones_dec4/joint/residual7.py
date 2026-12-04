import json,time,subprocess
from pathlib import Path
from joint_sat import IN,F
T=1981;D=json.load(open('banks7.json'));out=[]
for i,b in enumerate(D['maximal']):
 a=IN+b;st=time.monotonic();assert len(a)<=12
 q=' '.join(map(str,[4,4,8,5000000,T,len(a),*a]))+'\n'
 try:
  s=subprocess.run(['./free_bank'],input=q,text=True,capture_output=True,check=True,timeout=25)
  lines=s.stdout.splitlines();res=dict(index=i,free=b,status=lines[0].split()[0],counters=lines[0],path=lines[1:],seconds=time.monotonic()-st)
  if res['status']=='found':
   w=set(a)
   for l in lines[1:]:
    op,x,y,v=map(int,l.split());assert x in w and y in w and v==(x&y if op==0 else x|y);w.add(v)
   assert T in w and len(lines)-1<=8
 except subprocess.TimeoutExpired:res=dict(index=i,free=b,status='timeout',seconds=time.monotonic()-st)
 print(res,flush=True);out.append(res);Path('residual7.json').write_text(json.dumps(out,indent=2)+'\n')
print('FINAL',len(out),{s:sum(r['status']==s for r in out) for s in set(r['status'] for r in out)},flush=True)
