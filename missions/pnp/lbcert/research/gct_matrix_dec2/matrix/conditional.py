"""Support-conditioned restriction exclusions; numerical research only."""
import json,subprocess,time,collections,sys
from pathlib import Path
from census import catalogue,supports,subcores
from transfer import mandatory
from controls import inputs
def replay(t,n,m,allowed,k,u,lines):
    v=set(x for i,x in enumerate(inputs(n,m)) if allowed>>i&1)
    un=0;full=(1<<(n*m))-1
    for l in lines:
        op,x,y,z=map(int,l.split());assert x in v
        if op==2:assert z==full^x;un+=1
        else:assert y in v and z==(x&y if op==0 else x|y)
        v.add(z)
    assert t in v and un<=u and len(lines)<=k
def run(t,k,u,allowed,sec=4):
    st=time.monotonic()
    try:
        x=subprocess.run(['./paid36-mask'],input=f'4 4 {k} 300000 {t} {min(u,k)} 3 {allowed}\n',text=True,capture_output=True,check=True,timeout=sec)
    except subprocess.TimeoutExpired:return dict(status='timeout',seconds=time.monotonic()-st)
    lines=x.stdout.splitlines();a=lines[0].split()
    r=dict(status=a[0],nodes=int(a[1]),hits=int(a[2]),starts=int(a[3]),prunes=int(a[4]),seconds=time.monotonic()-st)
    if r['status']=='found':replay(t,4,4,allowed,k,u,lines[1:]);r['path']=lines[1:]
    return r
def main():
    t=int(sys.argv[1]);u=int(sys.argv[2]);bound=int(sys.argv[3])
    _,idx=catalogue()
    mono0=json.load(open('mono-core.json'));mono0=mono0['results'] if isinstance(mono0,dict) else mono0
    base={r['table']:r['lower'] for r in (json.load(open('core-15.json' if u>1 else 'core-1.json')) if u else mono0)}
    sset=supports(t,6,6)
    if not u:
        md=mandatory(t,6,6);sset=[s for s in sset if s&md==md]
    sset=[s for s in sset if s.bit_count()-1+bool(u)<=bound]
    cs=list(subcores(t));possible={s:[] for s in sset};immediate=set()
    for s in sset:
        for rr,cc,a,mask in cs:
            d=(s&~mask).bit_count();k=bound-d
            if k<base[idx[a]]:
                immediate.add(s);break
            ids=list(rr)+[6+j for j in cc];al=sum(1<<i for i,j in enumerate(ids) if s>>j&1)
            if al==0:immediate.add(s);break
            # Unrestricted core exact witness with budget does not decide this restricted problem.
            if al!=255:
                possible[s].append((k-base[idx[a]],-d,al.bit_count(),a,k,al,rr,cc))
    rem=set(sset)-immediate
    print('initial',len(sset),'unconditional exclusions',len(immediate),'remaining',len(rem),flush=True)
    out=[];cache={};start=time.monotonic()
    while rem and time.monotonic()-start<210:
        candidates=collections.defaultdict(set);keys={}
        for s in rem:
            for cand in sorted(possible[s])[:36]:
                _,_,_,a,k,al,rr,cc=cand
                key=a,k,al
                if key not in cache:
                    candidates[key].add(s);keys[key]=cand
        if not candidates:break
        key=max(candidates,key=lambda z:(len(candidates[z]),-keys[z][0],-keys[z][2],-z[1]))
        a,k,al=key;affected=candidates[key]
        r=run(a,k,u,al);cache[key]=r
        excluded=sorted(affected) if r['status']=='none' else []
        if excluded:rem.difference_update(excluded)
        record=dict(table=a,budget=k,allowed=al,excluded=excluded,**r)
        out.append(record)
        if excluded or len(out)%10==0:
            print('trial',len(out),key,r['status'],'excluded',len(excluded),'remain',len(rem),'seconds',round(time.monotonic()-start),flush=True)
        Path(f'conditional-{t}-{u}-{bound}.json').write_text(json.dumps(dict(target=t,maxnot=u,bound=bound,initial=sorted(sset),immediate=sorted(immediate),remaining=sorted(rem),trials=out),indent=2)+'\n')
    print('FINAL',len(out),'remaining',len(rem),sorted(rem),flush=True)
if __name__=='__main__':main()
