import json,subprocess,time,os,re
from pathlib import Path
from decomp import replay
from general_core import masks,atomic,full
def run(name,t,n,k,h,cap=1500000,seconds=20,flags=None):
 st=time.monotonic()
 try:p=subprocess.run(['./'+name],input=f'{n} {k} {h} {cap} {t:x}\n',text=True,capture_output=True,timeout=seconds,check=True,env=dict(os.environ,**(flags or {})))
 except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-st)
 lines=p.stdout.splitlines();s,node,hit=lines[0].split()
 r=dict(status=s,nodes=int(node),hits=int(hit),seconds=time.monotonic()-st)
 for key,v in re.findall(r'(rank|pair)=(\d+)',p.stderr):r[key]=int(v)
 if s=='found':
  ws={v:i for i,v in enumerate(masks(n))};g=[]
  for line in lines[1:]:
   op,a,b,z=line.split();a,b,z=[int(v,16) for v in (a,b,z)]
   assert a in ws
   if op=='n':assert z==full(n)^a;g.append(('not',[ws[a]]))
   else:assert b in ws and z==(a&b if op=='a' else a|b);g.append(('and' if op=='a' else 'or',[ws[a],ws[b]]))
   ws[z]=n+len(g)-1
  assert sum(op=='not' for op,_ in g)<=h and sum(op!='not' for op,_ in g)<=k
  replay(n,t,g,ws[t]);r['witness']=(g,ws[t])
 return r
def main():
 rows=json.load(open('decomp-results.json'));near=[r for r in rows if r['upper']-r['lower']<=1]
 # Include checked control cases and previously generated examples.
 cases=[dict(id='checked-128961',table=14829650437392924677,k=9,h=2),
        dict(id='checked-129514',table=18432383081182648512,k=9,h=2),
        dict(id='checked-128961-exclude',table=14829650437392924677,k=8,h=2)]
 cases.extend(dict(id=r['id'],table=r['table'],k=r['lower']-2,h=2) for r in near)
 out=[]
 for r in cases:
  a=run('paid-original',r['table'],6,r['k'],r['h'])
  b=run('paid-order',r['table'],6,r['k'],r['h'])
  if a['status'] in ('none','found') and b['status'] in ('none','found'):assert a['status']==b['status'],(r,a,b)
  print(r['id'], 'baseline', {k:v for k,v in a.items() if k!='witness'}, 'new', {k:v for k,v in b.items() if k!='witness'},flush=True)
  out.append(dict(r,baseline=a,ordered=b));atomic('paid-comparison.json',out)
 print('done',len(out),flush=True)
if __name__=='__main__':main()
