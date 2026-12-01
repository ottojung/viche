"""Reproduce small-circuit witnesses and independently audit numeric floors.

The recorded optimum is used solely as a search target, not trusted proof
material. With --rebuild, reconstruct a witness using independent search
instead of reading the stored gate list. This never runs Lean or the desk.
"""
import argparse,collections,concurrent.futures,json,subprocess,time
from pathlib import Path
from missions.pnp.lbcert.research.residual5 import census
from missions.pnp.lbcert.research.value_exact.census import Orbits,active
from missions.pnp.lbcert.research.value_factor import factoring,rewrite
from missions.pnp.lbcert.research.microcircuits import library

def invoke(binary,n,k,t,seconds,cap):
    st=time.monotonic()
    try:
        r=subprocess.run([str(binary.resolve())],input=f'{n} {k} {cap} {t:x}\n',
                         text=True,capture_output=True,timeout=seconds,check=True)
    except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-st),[]
    a=r.stdout.splitlines();status,nodes,hits=a[0].split()
    if status not in ('none','found','limit'):raise ValueError('invalid screen response')
    return dict(status=status,nodes=int(nodes),hits=int(hits),seconds=time.monotonic()-st),a[1:]

def decode(n,t,k,lines):
    m={sum(1<<x for x in range(1<<n) if x>>i&1):i for i in range(n)}
    g=[]
    for line in lines:
        op,x,y,z=line.split();x,y,z=(int(v,16) for v in (x,y,z))
        if op not in ('a','o') or z!=(x&y if op=='a' else x|y):
            raise ValueError('invalid gate path')
        g.append(('and' if op=='a' else 'or',[m[x],m[y]]));m[z]=n+len(g)-1
    w=rewrite.compact(n,g,m[t])
    if len(w[0])>k or not factoring.replay(t,n,*w):raise ValueError('gate path replay')
    return w

def run(item):
    q,mono,binary,seconds,rebuild=item;n,t,k=q['n'],q['table'],q['upper']
    w=q['witness']
    if rebuild:
        r,lines=invoke(mono,n,k,t,seconds,18000000)
        if r['status']!='found':return dict(n=n,table=t,upper=k,rebuild=r)
        w=decode(n,t,k,lines)
    if len(w[0])!=k or not factoring.replay(t,n,*w):raise ValueError('stored witness replay')
    r={'status':'trivial'} if k==0 else invoke(binary,n,k-1,t,seconds,10000000)[0]
    return dict(n=n,table=t,upper=k,witness=w,binary=r)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('monotone_search',type=Path);p.add_argument('binary_screen',type=Path)
    p.add_argument('output',type=Path);p.add_argument('--seconds',type=float,default=60)
    p.add_argument('--workers',type=int,choices=(1,2),default=1);p.add_argument('--rebuild',action='store_true')
    a=p.parse_args()
    rows,_,_=library.load()
    o=Orbits()
    want={(n,o.canon(t,n)[1]) for n in range(1,6) for t in census.monotone(n) if len(active(t,n))==n}
    if {(r['n'],r['table']) for r in rows}!=want:raise ValueError('census incomplete')
    out=[]
    with concurrent.futures.ProcessPoolExecutor(max_workers=a.workers) as ex:
        for r in ex.map(run,[(q,a.monotone_search,a.binary_screen,a.seconds,a.rebuild) for q in rows]):
            out.append(r);a.output.write_text(json.dumps(out,indent=2)+'\n')
    print(collections.Counter(r.get('binary',r.get('rebuild'))['status'] for r in out))
if __name__=='__main__':main()
