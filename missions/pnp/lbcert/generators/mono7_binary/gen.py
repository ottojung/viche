"""Fast monotone-equivalence source construction; refusal is not a lower bound."""
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

def matches(statement):
    # Avoid importing research modules into the shared discovery process.
    s = " ".join(statement.split())
    return (s.startswith("∀ s : ℕ, PEqualNP.MetaComplexity.HasCircuitSize 7 ")
            and "PEqualNP.MetaComplexity.Monotone2 C ∧ C.size ≤ s" in s)

def main():
    if len(sys.argv) != 4:
        return 2
    gid, source, output = sys.argv[1:]
    if not re.fullmatch(r"L-(?:meta|lib)-[0-9]+", gid):
        return 3
    budget = float(os.environ.get("PNP_GENERATOR_BUDGET_SECONDS", "600"))
    if budget < 2:
        return 3
    sys.path.insert(0, str(HERE.parents[4]))
    from missions.pnp.lbcert.research.mono7_binary import engine
    from missions.pnp.validate import InvalidCandidate
    stmt = Path(source).read_text()
    table = engine.parse(stmt)
    if table is None:
        return 3
    w = engine.witness(table, seconds=min(.7, budget / 4))
    if w is None or len(w[0]) > engine.bound(table)[0] + 1:
        return 3
    module = "PEqualNP.Outside." + gid.replace("-", "_")
    gap = dict(id=gid, module=module, file="lean/" + module.replace(".", "/") + ".lean",
               imports=["PEqualNP.Defs"], statement=stmt)
    try:
        data, _ = engine.build(gap, w)
    except (ValueError, InvalidCandidate):
        return 3
    Path(output).write_bytes(data)
    return 0

if __name__ == "__main__":
    sys.exit(main())
