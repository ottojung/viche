import pathlib,math,json
def parse(pattern):
    data=[]
    for f in pathlib.Path('.').glob(pattern):
        lines=f.read_text().strip().splitlines()
        if lines and lines[-1].startswith('P='):
            data.append({k:int(v) for k,v in (x.split('=') for x in lines[-1].split())})
    return sorted(data,key=lambda r:r['P'])
a=parse('mod-*.log');b=parse('norm-*.log')
raw=[r['P'] for r in a if not r['match8']]
norm=[r['P'] for r in b if not r['unequal_z'] and r['P'] in raw]
Q=math.prod(raw);R=math.prod(norm)
def cutoff(q,c,k):
    lo,hi=0,q+1
    while hi-lo>1:
        m=(lo+hi)//2
        if c*m**k<q:lo=m
        else:hi=m
    return lo
out=dict(raw=a,normalized=b,raw_primes=raw,normalized_primes=norm,
         raw_product=Q,normalized_product=R,
         raw_distinct_sum_cutoff=cutoff(Q,594,6),
         raw_equal_sum_cutoff=cutoff(Q,216,3),
         normalized_distinct_sum_cutoff=cutoff(R,3,2),
         normalized_equal_sum_cutoff=R-1)
pathlib.Path('bounds.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k not in ('raw','normalized')},indent=2))
