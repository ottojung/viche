"""A bounded alternative upper-bound search for decreasing seven-input tables."""
import argparse,collections,json,time
from pathlib import Path
from census7 import FULL,audit,monotone_witness
from binary import ge

def binary_floor(t):
    f=FULL^t
    return 1+ge.bounds.lower(ge.bounds.normalize(x for x in range(128) if f>>x&1))[0]

def alternatives(t,seconds):
    if not 0<t<FULL or any(t>>(x|1<<i)&1 and not t>>x&1 for x in range(128) for i in range(7)):
        return
    f=FULL^t
    for dual in (False,True):
        bits=[1-(f>>(127-x)&1) if dual else f>>x&1 for x in range(128)]
        for width in (1,3):
            w=monotone_witness.synthesize(7,bits,width=width,budget=seconds,decompose=False)
            if not w:continue
            g=[('or' if bool(tt[1])!=dual else 'and',[a,b]) for a,b,tt in w]
            g.append(('not',[6+len(g)]));out=6+len(g)
            if not audit(t,g,out):raise ValueError('alternative upper replay failed')
            yield g,out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('--seconds',type=float,default=.35);p.add_argument('--wall',type=float,default=240);a=p.parse_args()
    d=json.loads(a.source.read_text());counts=collections.Counter();start=time.monotonic()
    for q in d['rows']:
        if q.get('polarity')!=[1]*7:continue
        q['binary_floor']=binary_floor(q['table'])
    rows=sorted(d['rows'],key=lambda q:(q['upper'] is None, (q['upper'] or 99)-max(q['lower'],q.get('binary_floor',0))))
    for q in rows:
        if time.monotonic()-start>a.wall:break
        target=max(q['lower'],q.get('binary_floor',0))
        if q.get('polarity')!=[1]*7 or q['upper']==target:continue
        old=q['upper'];counts['attempted']+=1
        for w in alternatives(q['table'],a.seconds):
            k=len(w[0])
            if k<target:raise ValueError('contradictory bounds')
            if q['upper'] is None or k<q['upper']:
                q.update(upper=k,witness=w)
            if k==target:break
        if q['upper']!=old:
            counts['improved']+=1
            if old is None:counts['new_upper']+=1
            if q['upper']==target:counts['new_match']+=1
            print(q['gid'],old,'->',q['upper'],'floor',target,flush=True)
        if counts['attempted']%20==0:
            print(dict(counts),flush=True);a.output.write_text(json.dumps(d)+'\n')
    a.output.write_text(json.dumps(d)+'\n');print(dict(counts),flush=True)
if __name__=='__main__':main()
