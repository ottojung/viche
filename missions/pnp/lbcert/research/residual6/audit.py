"""Independent full-table exact-key screen of the cheap certificate bases."""
import argparse,json,subprocess,concurrent.futures,collections
from pathlib import Path
from missions.pnp.lbcert.research.residual6 import library

def check(binary,row):
    r=subprocess.run([str(binary)],input=f"6 {row['bound']-1} 1000000 {row['table']:x}\n",
                     text=True,capture_output=True,timeout=30,check=True)
    status,nodes,hits=r.stdout.split()
    return dict(table=row['table'],bound=row['bound'],status=status,nodes=int(nodes),hits=int(hits))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('binary',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args()
    rows=json.loads((library.HERE/'screen.json').read_text())
    rows=[r for r in rows if r['status']=='candidate-base' and r['cheap']['status']=='none']
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        out=list(pool.map(lambda r:check(a.binary.resolve(),r),rows))
    a.output.write_text(json.dumps(out,indent=2)+'\n')
    print(collections.Counter(r['status'] for r in out))
    if any(r['status']!='none' for r in out):raise SystemExit(1)
if __name__=='__main__':main()
