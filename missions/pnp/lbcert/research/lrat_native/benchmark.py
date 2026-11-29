"""Bounded historical general-circuit LRAT experiment. No Lean execution."""
import argparse
import hashlib
import json
from pathlib import Path
import time
from encoding import enc2, rep_rows, g_mask
from cert import solve

def run(n,m,mask,s,solver,seconds,output):
    if not (2<=n<=6 and 2<=m<=6 and 1<=s<=12 and 0<=mask<1<<(n*m)):
        raise ValueError("benchmark bounds")
    f=enc2(n+m,s,g_mask(n,m,mask),rep_rows(n,m))
    sha=hashlib.sha256(json.dumps(f,separators=(',',':')).encode()).hexdigest()
    print('formula',n,m,mask,s,len(f),sha,flush=True)
    t=time.monotonic()
    try:
        result,status=solve(f,solver,seconds)
    except ValueError as e:
        print('refused',str(e),round(time.monotonic()-t,2),flush=True)
        return
    print('result',status,round(time.monotonic()-t,2),{k:v for k,v in (result or {}).items() if k not in ('fk','words')},flush=True)
    if result:
        output.write_text(json.dumps(dict(n=n,m=m,mask=mask,bound=s,formula_sha256=sha,**result)))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('n',type=int);p.add_argument('m',type=int);p.add_argument('mask',type=int);p.add_argument('bound',type=int);p.add_argument('output',type=Path);p.add_argument('--seconds',type=float,default=30);p.add_argument('--solver',default=str(Path.home()/'.elan/toolchains/leanprover--lean4---v4.36.0/bin/cadical'))
    a=p.parse_args();run(a.n,a.m,a.mask,a.bound,a.solver,a.seconds,a.output)
