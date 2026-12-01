"""Research only: signed 1/2-gate care-set replacement on a one-hot promise.
No Lean, network, desk or publication calls.
"""
import argparse,json,random,time,itertools,hashlib,re,subprocess
from pathlib import Path

def bits(x):
    while x:
        b=x&-x;yield b.bit_length()-1;x^=b

def matrix_inputs(n):
    return [((1<<n)-1)<<(i*n) for i in range(n)]+[sum(1<<(i*n+j) for i in range(n)) for j in range(n)]

def action(op,a,b,full):
    return a&b if op==0 else a|b if op==1 else full^a

def evaluate(inp,gates,full,force=None):
    v=list(inp)
    for i,(op,a,b) in enumerate(gates,len(inp)):
        if not(0<=a<i and 0<=b<i and op in (0,1,2)):raise ValueError('invalid gate')
        v.append(force[1] if force is not None and i==force[0] else action(op,v[a],v[b],full))
    return v

def cones(n,gates):
    v=[0]*n
    for i,(op,a,b) in enumerate(gates,n):
        v.append(v[a]|(v[b] if op!=2 else 0)|(1<<(i-n)))
    return v

def fixed(n,gates,out,cut):
    seen=0;todo=[out]
    while todo:
        i=todo.pop()
        if i<n or i==cut or seen>>(i-n)&1:continue
        seen|=1<<(i-n);op,a,b=gates[i-n]
        todo.append(a)
        if op!=2:todo.append(b)
    return seen

def rebuild(inp,gates,out,full,cut=None,expr=None):
    n=len(inp);g=[];v=list(inp);known={t:i for i,t in enumerate(v)};memo={i:i for i in range(n)}
    def add(op,a,b):
        if op!=2:a,b=sorted((a,b))
        if op==2:b=a
        z=action(op,v[a],v[b],full)
        if z in known:return known[z]
        i=n+len(g);g.append((op,a,b));v.append(z);known[z]=i;return i
    def ex(x):
        if type(x)==int:return visit(x)
        op,a,b=x;return add(op,ex(a),ex(b) if op!=2 else ex(a))
    def visit(i):
        if i not in memo:
            if i==cut:memo[i]=ex(expr)
            else:
                op,a,b=gates[i-n];memo[i]=add(op,visit(a),visit(b) if op!=2 else visit(a))
        return memo[i]
    o=visit(out);live=cones(n,g)[o];ids={i:i for i in range(n)};r=[]
    for j in bits(live):
        op,a,b=g[j];ids[n+j]=n+len(r);r.append((op,ids[a],ids[b] if op!=2 else ids[a]))
    return r,ids[o]

def replacements(inp,gates,out,full,cut,rng,deadline,extra=0,two=True):
    n=len(inp);v=evaluate(inp,gates,full);c=cones(n,gates)
    care=evaluate(inp,gates,full,(cut,0))[out]^evaluate(inp,gates,full,(cut,full))[out]
    want=v[cut]&care
    f=fixed(n,gates,out,cut);bound=len(gates)+extra
    available=[(j,v[j]&care,c[j]|f) for j in range(len(v)) if not(c[j]>>(cut-n)&1)]
    # Keep several different cones for each truth value: cheaper alone need not
    # be cheaper after sharing. Limit enumeration by measured deadline.
    rng.shuffle(available)
    ans=[]
    def offer(cost,e):
        if cost<=bound:
            ans.append((cost,rng.random(),e))
    for i,a,ac in available:
        if a==want:offer(ac.bit_count(),i)
        if (care^a)==want:offer(ac.bit_count()+1,(2,i,i))
    # All binary one-gate replacements, including complemented result.
    pairs=[]
    for j,(i,a,ac) in enumerate(available):
        if time.monotonic()>=deadline:break
        for k,b,bc in available[j+1:]:
            cc=ac|bc;cost=cc.bit_count()+1
            if cost>bound:continue
            for op,z in ((0,a&b),(1,a|b)):
                if z==want:offer(cost,(op,i,k))
                if cost<bound and (care^z)==want:offer(cost+1,(2,(op,i,k),(op,i,k)))
                if two and cost<bound:pairs.append((z,cc,(op,i,k)))
    if two and time.monotonic()<deadline:
        # Prioritize pair operands in the correct direction and short cones.
        # For a third operand, matching required rows is a subset test.
        sup=[(i,a,ac) for i,a,ac in available if want&~a==0]
        sub=[(i,a,ac) for i,a,ac in available if a&~want==0]
        for j,(z,cc,e) in enumerate(pairs):
            if j%128==0 and time.monotonic()>=deadline:break
            if want&~z==0:
                for i,a,ac in sup:
                    if a&z==want:offer((ac|cc).bit_count()+2,(0,i,e))
            if z&~want==0:
                for i,a,ac in sub:
                    if a|z==want:offer((ac|cc).bit_count()+2,(1,i,e))
        # Two gates: AND/OR of existing input and NOT of another.
        for j,(i,a,ac) in enumerate(available):
            if time.monotonic()>=deadline:break
            for k,b,bc in available:
                cost=(ac|bc).bit_count()+2
                if cost>bound:continue
                z=care^b
                if a&z==want:offer(cost,(0,i,(2,k,k)))
                if a|z==want:offer(cost,(1,i,(2,k,k)))
    ans.sort(key=lambda x:x[:2])
    return ans[:80]

def optimize(inp,target,seed,full,seconds,rng,outfile,extra=1,two=True):
    original,original_o=seed;g,o=rebuild(inp,original,original_o,full);n=len(inp)
    assert evaluate(inp,g,full)[o]==target
    best=(g,o);current=len(g);end=time.monotonic()+seconds
    seen=set();rounds=0;probes=0;accepts=0;improved=0
    def save():
        outfile.write_text(json.dumps(dict(gates=best[0],output=best[1],cost=len(best[0]),rounds=rounds,probes=probes,accepted=accepts),indent=2)+'\n')
    save()
    while time.monotonic()<end:
        rounds+=1
        # Restart on the best after a bounded neutral/annealing walk.
        if rounds%8==0:g,o=best;seen.clear()
        order=list(range(n,n+len(g)));rng.shuffle(order)
        # Prioritize cuts with a large private cone; randomize to expose
        # genuinely new equivalent DAGs rather than cycle a single cut.
        order.sort(key=lambda i:-(len(g)-fixed(n,g,o,i).bit_count()+rng.random()*3))
        changed=False
        for cut in order:
            left=end-time.monotonic()
            if left<=0:break
            probes+=1
            budget=extra if rounds%4==0 and len(g)<=len(best[0])+1 else 0
            cand=replacements(inp,g,o,full,cut,rng,min(end,time.monotonic()+.15),budget,two)
            for cost,_,e in cand:
                ng,no=rebuild(inp,g,o,full,cut,e)
                if len(ng)>len(g)+budget or (ng==g and no==o):continue
                key=hashlib.sha256(repr((ng,no)).encode()).digest()
                if key in seen:continue
                if evaluate(inp,ng,full)[no]!=target:raise AssertionError('care replay failed')
                if len(ng)>len(g) and rng.random()>.12:continue
                if len(ng)==len(g) and rng.random()>.25:continue
                g,o=ng,no;seen.add(key);accepts+=1;changed=True
                if len(g)<len(best[0]):
                    best=(g,o);improved+=1;save()
                    print('best',len(g),'round',rounds,'cuts',probes,'accepted',accepts,flush=True)
                break
            if changed:break
        if rounds%10==0:print('progress',rounds,'best',len(best[0]),'current',len(g),'cuts',probes,'accepted',accepts,flush=True)
        if not changed and rounds%2==0:g,o=best;seen.clear()
    save();print('final',len(best[0]),'rounds',rounds,'cuts',probes,'accepted',accepts,'improved',improved,flush=True)
    return best

def load(mirror,rev,gid):
    path=f'lean/PEqualNP/Outside/L_meta_{gid}.lean';cmd=['git','--git-dir='+str(mirror)]
    blob=subprocess.check_output(cmd+['rev-parse',rev+':'+path],text=True).strip()
    src=subprocess.check_output(cmd+['show',rev+':'+path],text=True)
    if re.search(r'[\u0400-\u052f]',src):raise ValueError('unsupported source language')
    rows=[int(s.strip(),16) for s in re.search(r'\(\(\[(0x[0-9a-f, x]+)\] : List ℕ\)',src)[1].split(',')]
    gates=[tuple(map(int,x)) for x in re.findall(r'\(([01]),(\d+),(\d+)\)',src.split('let C :')[0])]
    n=len(rows);target=sum(x<<(i*n) for i,x in enumerate(rows));inp=matrix_inputs(n)
    o=2*n+len(gates)-1
    assert evaluate(inp,gates,(1<<(n*n))-1)[o]==target
    return blob,rows,gates,o

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mirror');p.add_argument('revision');p.add_argument('gid',type=int);p.add_argument('output',type=Path)
    p.add_argument('--seconds',type=float,default=120);p.add_argument('--seed',type=int,default=41);p.add_argument('--one',action='store_true')
    a=p.parse_args();blob,rows,g,o=load(a.mirror,a.revision,a.gid)
    n=len(rows);target=sum(x<<(i*n) for i,x in enumerate(rows));full=(1<<(n*n))-1
    print('source',a.revision,blob,'gates',len(g),'rows',n*n,flush=True)
    optimize(matrix_inputs(n),target,(g,o),full,a.seconds,random.Random(a.seed),a.output,extra=1,two=not a.one)
    doc=json.loads(a.output.read_text());doc.update(rows=rows,revision=a.revision,blob=blob,source=a.gid);a.output.write_text(json.dumps(doc,indent=2)+'\n')
if __name__=='__main__':main()
