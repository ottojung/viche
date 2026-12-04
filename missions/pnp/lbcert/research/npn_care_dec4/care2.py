"""Bounded witness experiment; replay every found circuit."""
import json,subprocess,time,random,sys
from pathlib import Path
from missions.pnp.lbcert.generators.hcsreuse import gen
def run(exe,n,t,k,seconds,seed):
    p=subprocess.run([exe,str(seconds),str(seed)],input=f'{n} {k} {t}\n',text=True,capture_output=True,timeout=seconds+5)
    if p.returncode==0:
        s=json.loads(p.stdout)['solution'];assert gen.valid((n,t,k),s)
        return {'solution':s,'diagnostic':p.stderr.strip()}
    return {'solution':None,'best':json.loads(p.stdout)['solution'] if p.stdout else None,'diagnostic':p.stderr.strip(),'exit':p.returncode}
def main():
    if '--control' in sys.argv:
        rng=random.Random(44);rows=[]
        for j in range(15):
            n=6;k=11;gs=[]
            for i in range(k):
                op=rng.choice(['and','or','not']);gs.append((op,[rng.randrange(n+i) for _ in range(1 if op=='not' else 2)]))
            t=gen.evaluate(n,(gs,n+k-1));r=run('./care2',n,t,k,0.4,j+1)
            rows.append(r)
        print('controls',sum(r['solution'] is not None for r in rows),'/',len(rows),flush=True)
        return
    data=json.loads(Path('npn-results.json').read_text())['targets'];rows=[]
    for gid,(q,stmt,pts) in sorted(data.items(),key=lambda x:-x[1][2]):
        n,t,k=q;st=time.monotonic();r=run('./care2',n,t,k,15,t)
        rows.append(dict(id=gid,table=t,bound=k,points=pts,statement=stmt,secs=time.monotonic()-st,**r))
        Path('care2-results.json').write_text(json.dumps(rows,indent=2)+'\n')
        print(gid,k,'FOUND' if r['solution'] is not None else r['diagnostic'],flush=True)
    print('DONE',sum(r['solution'] is not None for r in rows),'/',len(rows),flush=True)
if __name__=='__main__':main()
