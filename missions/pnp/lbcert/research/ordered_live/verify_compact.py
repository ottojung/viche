"""Decode the compact bank, then independently check root-reachable closure."""
import json, pathlib, struct, subprocess,time
def unpack(data):
    i=0
    def v():
        nonlocal i
        x=0;s=0
        while True:
            b=data[i];i+=1;x|=(b&127)<<s
            if b<128:return x
            s+=7
            assert s<=256
    d=v();words=struct.unpack_from('<'+'I'*d,data,i);i+=d*4
    assert list(words)==sorted(set(words))
    groups=v();states=[];b=max(d,2)
    for _ in range(groups):
        k,n=data[i:i+2];i+=2;cnt=v();prev=0
        for j in range(cnt):
            prev+=v();x=prev;s=[]
            for _ in range(n):s.append(words[x%b]);x//=b
            assert x==0
            states.append((k,tuple(reversed(s))))
    assert i==len(data) and len(set(states))==len(states)
    return states
def run(r,states):
    raw=b''.join(bytes([k,len(a)])+struct.pack('<'+'I'*len(a),*a) for k,a in states)
    st=time.monotonic()
    p=subprocess.run(['./compact_check','5',str(r['k']),str(r['table'])],input=raw,capture_output=True,timeout=60)
    return dict(code=p.returncode,output=p.stdout.decode().strip(),seconds=time.monotonic()-st)
def main():
    subprocess.run(['cc','-O3','-Wall','-Wextra','-Werror','compact_check.c','-o','compact_check'],check=True)
    rs=json.load(open('compact-results.json'));out=[]
    for r in rs:
        a=unpack(bytes.fromhex(pathlib.Path(r['id']+'-'+str(r['base'])+'-compact.hex').read_text()))
        check=run(r,a);assert check['code']==0,check
        missing=run(r,[(k,s) for k,s in a if k!=r['k']]);assert missing['code']!=0,missing
        o=dict(id=r['id'],base=r['base'],check=check,missing_root=missing)
        print(o,flush=True);out.append(o)
    pathlib.Path('compact-verified.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
