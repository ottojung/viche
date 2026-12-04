"""Compare the algebraic and exhaustive weakening checks on identical cases.

The exhaustive baseline is the actual assignment enumeration shape of
upstream L_pcx_183 (only variables occurring in each pair). All decisions
are kernel reductions, not native_decide or external solver trust.
"""
import argparse,json,os,resource,subprocess,time
from pathlib import Path
from emit_lean import clause,eq
from gauss_cert import certificate

def sources(data,limit):
    proof=data['proof'];b=data['b'];n=data['p']*b
    cases=[]
    for i,(D,h) in enumerate(proof):
        if h is None or h[0]!='w':continue
        C=proof[h[1]][0];w=certificate(C,D,n)
        mask=0
        for l in C+D:mask|=abs(l)
        vs=[j for j in range(n) if mask>>j&1]
        cases.append((i,C,D,w,vs))
    # A deterministic spread over the actual proof, not cherry-picked timings.
    if limit and limit<len(cases):
        cases=[cases[i*(len(cases)-1)//(limit-1)] for i in range(limit)] if limit>1 else cases[:1]
    common='''import AffineWeak
open PEqualNP.ProofComplexity Viche.AffineWeak
set_option maxRecDepth 100000
set_option maxHeartbeats 0
abbrev V := Fin 5 × Fin 2
'''
    old=r'''
def extA (a : V → Bool) (v : V) (b : Bool) : V → Bool :=
  fun w => if w = v then b else a w
def allA : List V → List (V → Bool)
  | [] => [fun _ => false]
  | v :: vs => (allA vs).flatMap (fun a => [extA a v false, extA a v true])
def satB (a : V → Bool) (C : LinClause V) : Bool :=
  decide (∃ q ∈ C, decide (Odd (q.1.filter (fun v => a v = true)).card) = q.2)
def wkB (vs : List V) (C D : LinClause V) : Bool :=
  decide (∀ q ∈ C, ∀ v ∈ q.1, v ∈ vs) &&
  decide (∀ q ∈ D, ∀ v ∈ q.1, v ∈ vs) &&
    (allA vs).all (fun a => !satB a C || satB a D)
'''
    alg=[];truth=[]
    for i,C,D,w,vs in cases:
        c=f'({clause(C,b)} : LinClause V)';d=f'({clause(D,b)} : LinClause V)'
        rows='['+', '.join('['+', '.join(eq(l,b) for l in row)+']' for row in w)+']'
        alg.append(f'example : checkWeak {c} {d} {rows} = true := by decide +kernel')
        vv='['+', '.join(f'({j//b}, {j%b})' for j in vs)+']'
        truth.append(f'example : wkB {vv} {c} {d} = true := by decide +kernel')
    Path('WeakBenchAlgebra.lean').write_text(common+'\n'.join(alg)+'\n')
    Path('WeakBenchTruth.lean').write_text(common+old+'\n'.join(truth)+'\n')
    return [dict(line=i,vars=len(vs),xor_rows=len(w)) for i,C,D,w,vs in cases]

def run(lean,path,seconds):
    st=time.monotonic();ru=resource.getrusage(resource.RUSAGE_CHILDREN)
    try:
        p=subprocess.run([lean,path],capture_output=True,text=True,timeout=seconds)
        status='passed' if p.returncode==0 else 'failed';msg=p.stdout[-2000:]+p.stderr[-1000:]
    except subprocess.TimeoutExpired:
        status='timeout';msg=''
    end=resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(status=status,wall_seconds=time.monotonic()-st,user_cpu_seconds=end.ru_utime-ru.ru_utime,system_cpu_seconds=end.ru_stime-ru.ru_stime,diagnostic=msg)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--limit',type=int,default=20);ap.add_argument('--seconds',type=float,default=180);ap.add_argument('--lean',default='lean');a=ap.parse_args()
    cases=sources(json.load(open('affine-witness.json')),a.limit)
    result=dict(cases=cases,algebra=run(a.lean,'WeakBenchAlgebra.lean',a.seconds))
    print('algebra',result['algebra'],flush=True)
    result['exhaustive']=run(a.lean,'WeakBenchTruth.lean',a.seconds)
    print('exhaustive',result['exhaustive'],flush=True)
    Path(f'weak-bench-{a.limit}.json').write_text(json.dumps(result,indent=2)+'\n')
