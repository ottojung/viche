# Joint output cone reduction, 2026-12-04

See joint/JOINT-REDUCTION.md. Research only, not a formal receipt.
Build live_banks.c and free_bank.c with cc -O3 -std=c11.
Run independent_live.py, banks6.py, banks7.py and residual6.py,
residual7.py, residual_live.py 8 in joint/. Python-sat needed
for the SAT controls and models. All five native live enumerations
reproduced independently in Python. The six/seven gate formula
bank results additionally match the native enumeration.
The remaining >=9 complement-cone stratum is unresolved.
See php/ for the independently audited, non-improving parity search.
