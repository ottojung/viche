import collections,json,random,subprocess,time
from pathlib import Path
from read_once_fast import exhaustive
rng=random.Random(20261204)
cases=[]; expected=[]
for n in range(1,5):
    for _ in range(15):
        rows=rng.randrange(3,9);full=(1<<rows)-1
        x=[rng.randrange(full+1) for _ in range(n)]
        for u in range(3):
            values=exhaustive(x,rows,u)
            for _ in range(10):
                p=rng.randrange(full+1);q=rng.randrange(full+1)&~p
                cases.append([n,rows,u,2000000,p,q,*x])
                expected.append(int(any(not(p&~v or q&v) for v in values)))
samples=json.load(open('read-once-fast-results.json'))
for a in samples:
    cases.append([a['n'],36,a['not_budget'],2000000,a['target'],((1<<36)-1)^a['target'],*a['signals']])
st=time.monotonic()
out=subprocess.check_output(['./ro_profile_cli'],input=''.join(' '.join(map(str,a))+'\n' for a in cases),text=True)
res=[tuple(map(int,a.split())) for a in out.splitlines()]
assert len(res)==len(cases)
assert all(a[0]==b for a,b in zip(res,expected))
print('Native independent controls',len(expected),flush=True)
for a,b in zip(samples,res[len(expected):]):
    assert b[0]!=1 or a['status']!='none',(a,b)
    assert b[0]!=0 or a['status']!='found',(a,b)
    a['native_status']={-1:'limit',0:'none',1:'found'}[b[0]]
    a['native_work']=b[1]
Path('read-once-profile-results.json').write_text(json.dumps(samples,indent=2)+'\n')
print('Native sample',collections.Counter(a['native_status'] for a in samples),'seconds',time.monotonic()-st,flush=True)
