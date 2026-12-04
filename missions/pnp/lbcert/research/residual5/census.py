"""Reproduce the complete five-input orbit census with an explicit C screen."""
import argparse,collections,json,subprocess,time
from pathlib import Path
from missions.pnp.lbcert.research.residual5 import library
from missions.pnp.lbcert.research.value_exact.census import Orbits,active
from missions.pnp.lbcert.research.value_factor import factoring

def monotone(n):
    if n==0:return [0,1]
    low=monotone(n-1)
    return [a|(z<<(1<<(n-1))) for a in low for z in low if a&z==a]

def critical(t,n=5):
    return [(x|1<<i,x) for x in range(1<<n) for i in range(n)
            if not x>>i&1 and not(t>>x&1) and t>>(x|1<<i)&1]

def run(t,tree):
    f=library.terms(t,5);B=library.b.lower(f)[0]
    w=factoring.synthesize(t,5,seconds=.04,trials=32)
    if not w:return dict(table=t,terms=f,old=B,status='no-witness')
    if not factoring.replay(t,5,*w):raise ValueError('witness replay')
    k=len(w[0])
    if k<B:raise ValueError('inconsistent constructive upper')
    out=dict(table=t,terms=f,old=B,upper=k,bound=B,status='old')
    if k==B:return out
    p=critical(t);xs=[a for a,z in p]+[z for a,z in p]
    words=[sum(((x>>i)&1)<<j for j,x in enumerate(xs)) for i in range(5)]
    out.update(pairs=p,results=[])
    for q in range(min(k-1,11),B-1,-1):
        start=time.monotonic()
        inp=f'5 {len(p)} {q} 40000\n'+'\n'.join(f'{x:x}' for x in words)+'\n'
        try:
            r=subprocess.run([str(tree)],input=inp,text=True,capture_output=True,
                             timeout=1.5,check=True)
            status=r.stdout.strip();nodes=int(r.stderr.split('states=')[-1])
            if status not in ('none','found','limit'):raise ValueError('bad screen result')
            if status=='none' and nodes>40000:raise ValueError('invalid screen count')
        except subprocess.TimeoutExpired:status='timeout';nodes=None
        out['results'].append(dict(k=q,status=status,nodes=nodes,seconds=time.monotonic()-start))
        if status=='none':
            out.update(bound=q+1,status='stronger',nodes=nodes);return out
    out['status']='unclosed';return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('tree',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args()
    ts=monotone(5)
    assert len(ts)==len(set(ts))==7581
    o=Orbits();full=[t for t in ts if len(active(t,5))==5]
    reps=sorted({o.canon(t,5)[1] for t in full})
    assert len(full)==6894 and len(reps)==180
    out=[]
    for t in reps:
        out.append(run(t,a.tree.resolve()))
        a.output.write_text(json.dumps(out,indent=2)+'\n')
    print(collections.Counter(r['status'] for r in out))
if __name__=='__main__':main()
