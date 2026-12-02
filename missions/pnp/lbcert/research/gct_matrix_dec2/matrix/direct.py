import json,sys,time,subprocess
from pathlib import Path
from conditional import replay
def main():
 t=int(sys.argv[1]);k=int(sys.argv[2]);s=int(sys.argv[3]);secs=float(sys.argv[4]);out=[]
 for u in range(1,k-s.bit_count()+2):
  st=time.monotonic()
  try:
   q=subprocess.run(['./paid36-root'],input=f'6 6 {k} 12000000 {t} {k} 3 {s} 1 {u}\n',text=True,capture_output=True,check=True,timeout=secs)
   ls=q.stdout.splitlines();h=ls[0].split()
   row=dict(status=h[0],nodes=int(h[1]),hits=int(h[2]),starts=int(h[3]),prunes=int(h[4]))
   if h[0]=='found':replay(t,6,6,s,k,u,ls[1:]);row['path']=ls[1:]
  except subprocess.TimeoutExpired:row=dict(status='timeout')
  row.update(u=u,seconds=time.monotonic()-st)
  out.append(row);print(t,k,s,row,flush=True)
  Path(f'direct-{t}-{k}-{s}.json').write_text(json.dumps(out,indent=2)+'\n')
  if row['status']=='found':break
if __name__=='__main__':main()
