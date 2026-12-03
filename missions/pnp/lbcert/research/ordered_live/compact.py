"""Research-only memoized free-complement exclusion storage experiment."""
import collections, json, pathlib, struct, subprocess, time, zlib
from general_core import *
def compressed_table(base):
    a=base['active']
    return sum(((base['table']>>sum(((r>>j)&1)<<i for j,i in enumerate(a)))&1)<<r for r in range(1<<len(a)))
def varint(n):
    out=bytearray()
    while n>=128:out.append((n&127)|128);n>>=7
    out.append(n);return out
def pack(states):
    words=sorted({w for k,s in states for w in s})
    d={w:i for i,w in enumerate(words)};b=max(len(words),2)
    groups=collections.defaultdict(list)
    for k,s in states:
        x=0
        for w in s:x=x*b+d[w]
        groups[k,len(s)].append(x)
    out=bytearray(varint(len(words)))
    for w in words:out+=struct.pack('<I',w)
    out+=varint(len(groups))
    for (k,n),vals in sorted(groups.items()):
        out+=bytes([k,n])+varint(len(vals));prev=0
        for v in sorted(vals):out+=varint(v-prev);prev=v
    return out
def read(path):
    raw=path.read_bytes();i=0;states=set()
    while i<len(raw):
        k,n=raw[i:i+2];i+=2
        assert n and i+4*n<=len(raw)
        s=struct.unpack_from('<'+'I'*n,raw,i);i+=4*n
        assert s==tuple(sorted(set(s)))
        states.add((k,s))
    return states
def main():
    src=pathlib.Path('binary_live.c').read_text()
    src=src.replace('static Entry *mem;', 'static Entry *mem;static FILE *dump;')
    needle=' Entry *e=&mem[s];\n for(unsigned i=0;i<16;i++)'
    repl=' if(dump){unsigned char h[2]={(unsigned char)k,(unsigned char)n};fwrite(h,1,2,dump);for(int j=0;j<n;j++){uint32_t w=(uint32_t)a[j];fwrite(&w,4,1,dump);}}\n'+needle
    assert src.count(needle)==1
    src=src.replace(needle,repl).replace('int main(void){','int main(void){dump=fopen("states.raw","wb");if(!dump)return 2;')
    pathlib.Path('binary_dump.c').write_text(src)
    subprocess.run(['cc','-O3','-Wall','-Wextra','-Werror','binary_dump.c','-o','binary_dump'],check=True)
    results=[]
    for q in json.load(open('exact-followup.json')):
        for idx,b in enumerate(q['meta']['bases']):
            t=compressed_table(b);n=len(b['active']);k=b['bound']-1
            assert n==5
            st=time.monotonic()
            p=subprocess.run(['./binary_dump'],input=f'{n} {k} 3000000 {t:x}\n',text=True,capture_output=True,timeout=60,check=True)
            assert p.stdout.startswith('none '),p.stdout
            states=read(pathlib.Path('states.raw'))
            r=dict(id=q['id'],base=idx,table=t,k=k,native=p.stdout.strip(),seconds=time.monotonic()-st,states=len(states),slack={str(k+1-len(s)):0 for k,s in states},variants=[])
            for kk,s in states:r['slack'][str(kk+1-len(s))]+=1
            for threshold in (0,1,2,3,4,5):
                keep={(kk,s) for kk,s in states if kk+1-len(s)>=threshold}
                enc=pack(keep)
                r['variants'].append(dict(min_slack=threshold,states=len(keep),bytes=len(enc),zlib_bytes=len(zlib.compress(enc,9))))
                if threshold==1:
                    pathlib.Path(q['id']+'-'+str(idx)+'-compact.hex').write_text(enc.hex()+'\n')
            print(json.dumps(r),flush=True);results.append(r)
            pathlib.Path('compact-results.json').write_text(json.dumps(results,indent=2)+'\n')
    pathlib.Path('states.raw').unlink(missing_ok=True)
if __name__=='__main__':main()
