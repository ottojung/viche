#!/usr/bin/env python3
"""Seven-input monotone-equals-general circuit generator.

Family (78 offerable open steps at 2026-11-30T15:50Z):

    ∀ s, HasCircuitSize 7 f s →
      ∃ C, Monotone2 C ∧ C.size ≤ s ∧ ∀ x : Fin 7 → Bool, C.eval = f

This reuses the reviewed six-input engine ``onenot/monosix.py`` unchanged,
except that its parse guard is widened from n=6 to n=7. The proof template
(public merged L-meta-13175, Apache-2.0) is already n-parameterised: its
BitVec widths and row count are replaced from the instance data. Synthesis,
critical pairs, the compiled live-set screen, the witness audit and the emitted
Lean are all produced by the existing engine. No relay, remote transport,
compilation, lease or publication happens here.
"""
import hashlib
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
HELPER = HERE.parent.parent / "onenot"
sys.path.insert(0, str(HELPER))
sys.path.insert(0, str(HERE.parent.parent))
import monosix                                  # noqa: E402
from screen_binary import cached_screen         # noqa: E402


def table_literal7(body):
    """Seven-input table literal (39 digits exceed lbparse's 20-digit cap)."""
    b = re.sub(r"\s+", " ", body.strip())
    m = re.fullmatch(
        r"Nat\.testBit\s+\(?(\d{1,40})\)?\s+"
        r"\(∑ i : Fin 7, if x i then 2 \^ \(i : ℕ\) else 0\)", b)
    if not m:
        return None
    T = int(m.group(1))
    return T if T.bit_length() <= 128 else None

TEMPLATE = HERE.parent / "monosix" / "template.lean"
TEMPLATE_SHA = "618cc509b1f7ecd5ca7ce8f30d6b64ffaca623c732b9ac32236e63b23a2a7e26"
STATE_CAP = int(os.environ.get("MONOSEVEN_STATE_CAP", "8000000"))


def parse7(statement):
    text = re.sub(r"\s+", " ", statement.strip())
    if text.startswith("(") and text.endswith(")"):
        text = text[1:-1].strip()
    m = monosix.HEAD_RE.fullmatch(text)
    if not m or m.group(1) != m.group(2) or m.group(3).strip() != m.group(4).strip():
        return None
    n, body = int(m.group(1)), m.group(3).strip()
    if n != 7:
        return None
    T = table_literal7(body)
    if T is None:
        return None
    f = [(T >> r) & 1 for r in range(1 << n)]
    return n, body, f


def matches(statement):
    return parse7(statement) is not None



def main():
    # Patch the shared engine only in this child process: importing this module
    # in the discovery process must not change monosix's own six-input parse.
    monosix.parse = parse7
    monosix.STATE_CAP = STATE_CAP
    started = time.monotonic()
    if len(sys.argv) != 4:
        return 2
    gid, source, output = sys.argv[1:]
    if not re.fullmatch(r"L-(?:meta|lib)-[0-9]+", gid):
        return 3
    stmt = Path(source).read_text()
    if parse7(stmt) is None:
        sys.stderr.write("statement not in the seven-input monotone equivalence family\n")
        return 3
    if hashlib.sha256(TEMPLATE.read_bytes()).hexdigest() != TEMPLATE_SHA:
        raise ValueError("monosix template digest mismatch")
    monosix.TEMPLATE = str(TEMPLATE)
    budget = float(os.environ.get("PNP_GENERATOR_BUDGET_SECONDS", "600"))
    binary = cached_screen(HELPER / "lsearch.c",
                           budget=min(30, max(0, budget - (time.monotonic() - started) - 0.25)))
    if binary is None:
        sys.stderr.write("local live-set screening compiler unavailable\n")
        return 3
    text, why = monosix.solve(gid, stmt, binary=binary,
                              budget=max(0, budget - (time.monotonic() - started) - 0.25))
    if text is None:
        sys.stderr.write(str(why) + "\n")
        return 3
    Path(output).write_text(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
