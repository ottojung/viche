"""Strengthen the bounded degree-two census with exact-key binary screens."""
import argparse,collections,concurrent.futures,json,subprocess,time
from pathlib import Path
import degree_two as d

def run_one(item):
 n,r=item;f=d.terms(r['edges']);w,t=d.table(f);k=r['threshold'][1]-1
 try:
  z=subprocess.run(['./screen128_exact'],input=f'{w} {k} 2000000 {t:x}\n',text=True,capture_output=True,timeout=35,check=True).stdout.split()
 except subprocess.TimeoutExpired:z=['timeout']
 return dict(n=n,mask=r['mask'],width=w,table=t,k=k,result=z[0],nodes=int(z[1]) if len(z)>1 else None,original=r)

def main():
 a=[]
 for n in (6,7):
  for r in json.load(open(f'degree-{n}.json'))['rows']:
   if r['status']=='unresolved':a.append((n,r))
 out=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e:
  for r in e.map(run_one,a):
   out.append(r);print(r['n'],r['mask'],r['result'],r['nodes'],flush=True)
   Path('degree-refine.json').write_text(json.dumps(out,indent=2)+'\n')
 print('final',collections.Counter(r['result'] for r in out),flush=True)
if __name__=='__main__':main()
