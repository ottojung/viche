#!/usr/bin/env python3
"""Read a single current operating-policy section, never a historical fallback."""
import argparse
import os
from pathlib import Path
import sys

SECTIONS = ("reporting", "dialogue", "economy", "recovery", "knowledge")


def read_section(town, section):
    if section not in SECTIONS:
        raise ValueError("unknown policy section")
    path = Path(town) / "government/INSTITUTIONAL-MANUAL.md"
    if not path.is_file() or path.is_symlink():
        raise ValueError("mandatory operating manual missing or not regular")
    raw = path.read_bytes()
    begin = ("<!-- viche-policy:" + section + ":begin -->\n").encode()
    end = ("<!-- viche-policy:" + section + ":end -->\n").encode()
    if raw.count(begin) != 1 or raw.count(end) != 1:
        raise ValueError("missing or duplicate policy section: " + section)
    start = raw.index(begin) + len(begin)
    stop = raw.index(end)
    value = raw[start:stop]
    if stop <= start or not value.strip() or b"<!-- viche-policy:" in value:
        raise ValueError("empty or nested policy section: " + section)
    return value


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("section", choices=SECTIONS)
    p.add_argument("--town", default=os.environ.get("VICHE_TOWN_ROOT", "/var/lib/lubko/wd/viche"))
    a = p.parse_args()
    try:
        sys.stdout.buffer.write(read_section(a.town, a.section))
    except (OSError, ValueError) as exc:
        print("policy: " + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
