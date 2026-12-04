"""Small-circuit observability resynthesis with full independent replay.
Search only, never a lower-bound certificate.
"""
import random,time
from itertools import combinations

def vals(n,gates,out,override=None):
    full=(1<<(1<<n))-1
    v=[sum(1<<x for x in range(1<<n) if x>>i&1) for i in range(n)]
    for j,(op,a) in enumerate(gates,n):
        if override and j==override[0]:w=override[1]
        elif op=='and':w=v[a[0]]&v[a[1]]
        elif op=='or':w=v[a[0]]|v[a[1]]
        elif op=='not':w=full^v[a[0]]
        else:raise ValueError(op)
        v.append(w)
    return v

def replay(n,gs,out,target):
    for x in range(1<<n):
        v=[bool(x>>i&1) for i in range(n)]
        for op,a in gs:
            if any(not 0<=i<len(v) for i in a):return False
            if op=='and' and len(a)==2:v.append(v[a[0]] and v[a[1]])
            elif op=='or' and len(a)==2:v.append(v[a[0]] or v[a[1]])
            elif op=='not' and len(a)==1:v.append(not v[a[0]])
            else:return False
        if not 0<=out<len(v) or v[out]!=bool(target>>x&1):return False
    return True

def compact(n,gates,out,replace=None):
    memo={i:i for i in range(n)};uniq={};new=[]
    def visit(x):
        if x not in memo:
            if replace and x==replace[0]:memo[x]=term(replace[1])
            else:
                op,args=gates[x-n]
                memo[x]=term((op,*args))
        return memo[x]
    def term(e):
        if isinstance(e,int):return visit(e)
        op,*a=e;a=[term(x) for x in a]
        if op!='not':
            if a[0]==a[1]:return a[0]
            a.sort()
        elif a[0]>=n and new[a[0]-n][0]=='not':return new[a[0]-n][1][0]
        key=op,tuple(a)
        if key not in uniq:
            uniq[key]=n+len(new);new.append((op,a))
        return uniq[key]
    o=visit(out)
    return new,o

def moves(n,gs,out,deadline,neutral,rng,allow_not):
    full=(1<<(1<<n))-1;v=vals(n,gs,out);size=len(gs)
    ancestors=[0]*n
    for j,(_,a) in enumerate(gs):
        m=1<<j
        for i in a:m|=ancestors[i]
        ancestors.append(m)
    js=list(range(n,n+size));rng.shuffle(js)
    best=size if neutral else size-1
    result=[]
    for j in js:
        if time.monotonic()>=deadline:break
        bit=1<<(j-n)
        prior=[i for i in range(n+size) if not ancestors[i]&bit]
        a=vals(n,gs,out,(j,0))[out];b=vals(n,gs,out,(j,full))[out]
        care=a^b;goal=v[j]&care
        def outside(x):
            if x<n or x==j:return 0
            m=1<<(x-n)
            for i in gs[x-n][1]:m|=outside(i)
            return m
        live=outside(out)
        def consider(e,mask,cost,table):
            nonlocal best,result
            if table&care!=goal:return
            total=(live|mask).bit_count()+cost
            if total>best:return
            cand=compact(n,gs,out,(j,e));total=len(cand[0])
            if total>best or cand==(gs,out):return
            if total<best:best=total;result=[]
            if len(result)<256:result.append(cand)
        for i in prior:
            consider(i,ancestors[i],0,v[i])
            if allow_not:consider(('not',i),ancestors[i],1,full^v[i])
        pairs=[]
        for i,k in combinations(prior,2):
            m=ancestors[i]|ancestors[k]
            if (live|m).bit_count()+1>best:continue
            for op,t in [('and',v[i]&v[k]),('or',v[i]|v[k])]:
                consider((op,i,k),m,1,t)
                if (live|m).bit_count()+2<=best:pairs.append((op,i,k,t,m))
        for op,i,k,t,m in pairs:
            for z in prior:
                mask=m|ancestors[z]
                if (live|mask).bit_count()+2>best:continue
                consider(('and',(op,i,k),z),mask,2,t&v[z])
                consider(('or',(op,i,k),z),mask,2,t|v[z])
            if allow_not:consider(('not',(op,i,k)),m,2,full^t)
    return result

def solve(n,target,seed,seconds=2,lower=0,seednum=42,allow_not=True):
    rng=random.Random(seednum);start=time.monotonic();end=start+seconds
    best=cur=compact(n,*seed);assert replay(n,*cur,target)
    seen=set();rounds=0;improvements=0
    while time.monotonic()<end and len(best[0])>lower:
        choices=moves(n,*cur,end,True,rng,allow_not)
        choices=[x for x in choices if repr(x) not in seen]
        if not choices:break
        cur=rng.choice(choices);seen.add(repr(cur));rounds+=1
        if not replay(n,*cur,target):raise ValueError('ODC replacement changed output')
        if len(cur[0])<len(best[0]):best=cur;improvements+=1;seen.clear()
    return best,dict(rounds=rounds,improvements=improvements,seconds=time.monotonic()-start)

def test():
    rng=random.Random(132)
    for i in range(60):
        n=5;g=[]
        for j in range(9):
            op=rng.choice(['and','or','not'])
            g.append((op,rng.sample(range(n+j),1 if op=='not' else 2)))
        o=n+len(g)-1;t=vals(n,g,o)[o]
        h,report=solve(n,t,(g,o),.025)
        assert replay(n,*h,t) and len(h[0])<=len(g)
    print('60 randomized full-replay controls passed')
if __name__=='__main__':test()
