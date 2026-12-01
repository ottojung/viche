"""Bit-parallel circuit replay helpers extracted from signed care research."""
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
