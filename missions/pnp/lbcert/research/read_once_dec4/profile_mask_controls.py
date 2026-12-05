import subprocess
from controls import inputs
from itertools import combinations
def brute(n,m,k,u,allowed):
    full=(1<<(n*m))-1
    v=inputs(n,m)
    starts=frozenset(x for i,x in enumerate(v) if allowed>>i&1)
    frontier={(starts,0)}
    reached=set(starts)
    for _ in range(k):
        nxt=set()
        for ws,un in frontier:
            for a,b in combinations(ws,2):
                for z in (a&b,a|b):
                    if z not in ws:nxt.add((ws|{z},un));reached.add(z)
            if un<u:
                for a in ws:
                    z=full^a
                    if z not in ws:nxt.add((ws|{z},un+1));reached.add(z)
        frontier=nxt
    return reached
def main():
    tested=0
    for allowed in range(1,16):
        for k in range(4):
            for u in range(min(k,1)+1):
                want=brute(2,2,k,u,allowed)
                for t in range(1,15):
                    p=subprocess.run(['./paid36-profile'],input=f'2 2 {k} 10000 {t} {u} 4 {allowed}\n',text=True,capture_output=True,check=True)
                    assert (p.stdout.split()[0]=='found')==(t in want),(allowed,k,u,t,p.stdout)
                    tested+=1
    print('PASS',tested,'support-mask controls')
if __name__=='__main__':main()
