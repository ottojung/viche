"""Constructive extension of exact minimal matrix cores by gate insertion."""
import itertools,random,collections,json,time
from pathlib import Path
from missions.pnp.lbcert.generators.promise import gen as p
from core_library import mandatory,transpose
from restrict import replay,cone
N=12
FULL=(1<<36)-1
INPUTS=[sum(1<<(i*6+j) for i in range(6) for j in range(6) if (i==x if x<6 else j==x-6)) for x in range(12)]
def table(w):
 v=INPUTS.copy()
 for op,args in w[0]:
  v.append(p.bit_eval(v,FULL,(op,args)))
 return v[w[1]]
def mask(rs,cs):
 return sum(1<<(i*6+j) for i in rs for j in cs)
def sig(w):
 return tuple((op,tuple(a)) for op,a in w[0]),w[1]
def embed(z,t,rr,cc):
 # Source and target are same orbit, possibly transposed.
 a=('matrix',4,4,99,z['table'],'Monotone2')
 b=('matrix',4,4,99,t,'Monotone2')
 w=z['witness'];v=p.transport(a,b,w)
 if v is None:
  def tr(i):return i+4 if i<4 else i-4 if i<8 else i
  a=('matrix',4,4,99,transpose(z['table']),'Monotone2')
  v=p.transport(a,b,([(op,[tr(i) for i in args]) for op,args in w[0]],tr(w[1])))
 if v is None:raise ValueError('orbit transport failed')
 m=list(rr)+[6+j for j in cc]
 def wire(i):return m[i] if i<8 else i+4
 return ([(op,[wire(i) for i in a]) for op,a in v[0]],wire(v[1]))

def add_gate(w,x,src,op,chosen):
 g,o=w;pos=0 if src<N else src-N+1
 # New wire index is N+pos; all original gates at or after pos shift.
 idx=N+pos
 def orig(i):return i+1 if i>=idx else i
 def ref(i,j):return idx if i==src and j in chosen else orig(i)
 out=[]
 for j,(q,a) in enumerate(g):
  if j==pos:out.append((op,[orig(src),x]))
  out.append((q,[ref(i,j) for i in a]))
 if pos==len(g):out.append((op,[orig(src),x]))
 return out,ref(o,len(g))

def extend(w,x,t,domain,budget):
 z=table(w)
 if (z^t)&domain==0:yield w
 if len(w[0])>=budget:return
 g,o=w;live=cone(g,o,N)
 for src in sorted(live):
  if src==x:continue
  uses=[j for j,(_,a) in enumerate(g) if src in a]
  if o==src:uses.append(len(g))
  if not uses:continue
  if len(uses)>7:
   choices=[tuple(uses)]+[(j,) for j in uses]
  else:
   choices=[tuple(uses[i] for i in range(len(uses)) if b>>i&1) for b in range(1,1<<len(uses))]
  for chosen in choices:
   for op in ('or','and'):
    q=add_gate(w,x,src,op,set(chosen))
    if (table(q)^t)&domain==0:yield q

def choices(r,cores,idx,desired):
 t=r['table'];mr,mc=mandatory(t,6,6)
 a=[]
 for rr in itertools.combinations(range(6),4):
  for cc in itertools.combinations(range(6),4):
   c=sum((t>>(i*6+j)&1)<<(4*x+y) for x,i in enumerate(rr) for y,j in enumerate(cc))
   if not 0<c<65535:continue
   z=cores[idx[c]];saved=len(set(mr)-set(rr))+len(set(mc)-set(cc))
   bound=z['lower']+saved
   # Equality-bound cores are more useful than arbitrary ones.
   if bound>=desired-1:a.append((bound,z['lower'],rr,cc,c,z))
 a.sort(key=lambda x:(-x[0],x[1],x[4]))
 return a

def solve(r,cores,idx,desired,seconds=10,seed=234):
 t=r['table'];deadline=time.monotonic()+seconds;rng=random.Random(seed^t)
 a=choices(r,cores,idx,desired);tried=0;expanded=0
 for _,_,rr,cc,c,z in a[:10]:
  if time.monotonic()>deadline:break
  w=embed(z,c,rr,cc)
  assert (table(w)^t)&mask(rr,cc)==0
  missing=sorted(set(range(N))-(set(rr)|{6+j for j in cc}))
  orders=list(itertools.permutations(missing));rng.shuffle(orders)
  for order in orders[:8]:
   if time.monotonic()>deadline:break
   tried+=1;rs=set(rr);cs=set(cc);beam=[w]
   for x in order:
    if time.monotonic()>deadline:break
    (rs if x<6 else cs).add(x if x<6 else x-6);dom=mask(rs,cs)
    out={}
    for v in beam:
     for q in extend(v,x,t,dom,desired):
      expanded+=1;out.setdefault(sig(q),q)
     if time.monotonic()>deadline:break
    if not out:break
    beam=sorted(out.values(),key=lambda q:(len(q[0]),(table(q)^t).bit_count(),rng.random()))[:12]
    if dom==FULL:
     for q in beam:
      if table(q)!=t:continue
      prob=('matrix',6,6,desired,t,'Monotone2')
      q=p.compact(prob,*q) or q
      assert p.valid(prob,q) and replay(6,6,q)==t
      return dict(status='found',witness=q,upper=len(q[0]),core=c,canonical=z['table'],rows=rr,cols=cc,order=order,tried=tried,expanded=expanded)
 return dict(status='unknown',tried=tried,expanded=expanded)

if __name__=='__main__':
 import concurrent.futures
 cores={x['table']:x for x in json.load(open('core-complete.json'))}
 idx={int(k):v for k,v in json.load(open('orbits.json'))['index'].items()}
 r=json.load(open('snapshot.json'));lb={x['id']:x['lower'] for x in json.load(open('transfer-deep.json'))}
 a={x['id']:x for x in json.load(open('scan-results.json'))}
 a.update((x['id'],dict(upper=x['baseline'],witness=x['witness'])) for x in json.load(open('priority.json')))
 rs=[]
 for x in r:
  if not x['offer']:continue
  v=a.get(x['id'],{}).get('upper');b=lb[x['id']]
  if v==b or b>x['packet']['value_max']:continue
  rs.append((x,v,b))
 rs.sort(key=lambda x:((x[1] or 99)-x[2],-x[0]['points']))
 rs=rs[:35]
 def item(q):
  r,old,b=q
  x=solve(r,cores,idx,b,seconds=10)
  return dict(id=r['id'],table=r['table'],old=old,lower=b,**x)
 out=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e:
  for x in e.map(item,rs):
   out.append(x);print(len(out),x['id'],x['old'],x['lower'],x['status'],x.get('upper'),x['tried'],x['expanded'],flush=True)
   Path('lift-results.json').write_text(json.dumps(out,indent=2)+'\n')
 print('done',len(out),sum(x['status']=='found' for x in out),flush=True)
