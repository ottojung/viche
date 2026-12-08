#!/usr/bin/env python3
"""Validate actual tracked Git tree entries, not an unpacked working directory.

Strict mode is the permanent acceptance criterion. A supplied base allows
only non-increasing file counts and aggregate bytes while migrating a legacy
oversized tree. Each limit becomes strict independently once reached.
"""
import argparse
import subprocess
import sys
import tempfile

MAX_BYTES = 1_000_000  # strictly less than one decimal MB
MAX_FILES = 100       # strictly less than one hundred
MAX_TOTAL_BYTES = 10_000_000  # strictly less than ten decimal MB


def tree_entries(revision, cwd=None):
    raw = subprocess.check_output(
        ["git", "ls-tree", "-r", "-l", "-z", "--full-tree", revision], cwd=cwd)
    entries = []
    for item in raw.split(b"\0"):
        if not item:
            continue
        meta, path = item.split(b"\t", 1)
        mode, kind, oid, size = meta.split()
        entries.append((path, kind, int(size) if size != b"-" else None))
    return entries


def total_bytes(entries):
    return sum(size or 0 for _, _, size in entries)


def violations(entries, base_count=None, base_bytes=None):
    issues = []
    for path, kind, size in entries:
        if kind != b"blob" or size is None:
            issues.append(f"{path!r}: non-blob entry; external Git submodules are not self-contained")
        elif size >= MAX_BYTES:
            issues.append(f"{path!r}: {size} bytes (must be < {MAX_BYTES})")
    count = len(entries)
    if count >= MAX_FILES and (base_count is None or base_count < MAX_FILES or count > base_count):
        issues.append(f"{count} tracked files (must be < {MAX_FILES}; migration base={base_count})")
    total = total_bytes(entries)
    if total >= MAX_TOTAL_BYTES and (base_bytes is None or base_bytes < MAX_TOTAL_BYTES or total > base_bytes):
        issues.append(f"{total} tracked bytes (must be < {MAX_TOTAL_BYTES}; migration base={base_bytes})")
    return issues


def self_test():
    # Exercise the real Git-object parser, including whitespace in filenames.
    with tempfile.TemporaryDirectory(prefix="viche-limits-") as tmp:
        def git(*args, data=None):
            return subprocess.check_output(["git", *args], cwd=tmp, input=data).strip()
        git("init", "-q")
        small = git("hash-object", "-w", "--stdin", data=b"x")
        near = git("hash-object", "-w", "--stdin", data=b"x" * (MAX_BYTES - 1))
        over = git("hash-object", "-w", "--stdin", data=b"x" * MAX_BYTES)
        def tree(n, first=small):
            items = [b"100644 blob " + (first if i == 0 else small) +
                     b"\tfile %03d" % i + b"\0" for i in range(n)]
            return tree_entries(git("mktree", "-z", data=b"".join(items)).decode(), tmp)
        assert not violations(tree(99, near))
        assert violations(tree(99, over))
        assert violations(tree(100))
        assert not violations(tree(100), 100)
        assert not violations(tree(100), 101)
        assert violations(tree(101), 100)
        assert violations(tree(100), 99)
        assert not violations(tree(99), 100)
        assert violations([(b"external", b"commit", None)])
        # Identical blob contents at distinct paths must each count.
        def aggregate(n):
            entries = [(b"part-%d" % i, b"blob", n // 20 + (i < n % 20))
                       for i in range(20)]
            assert total_bytes(entries) == n
            return entries
        assert not violations(aggregate(MAX_TOTAL_BYTES - 1))
        assert violations(aggregate(MAX_TOTAL_BYTES))
        assert violations(aggregate(MAX_TOTAL_BYTES + 1))
        assert not violations(aggregate(MAX_TOTAL_BYTES), 20, MAX_TOTAL_BYTES + 1)
        assert not violations(aggregate(MAX_TOTAL_BYTES), 20, MAX_TOTAL_BYTES)
        assert violations(aggregate(MAX_TOTAL_BYTES + 1), 20, MAX_TOTAL_BYTES)
        assert violations(aggregate(MAX_TOTAL_BYTES), 20, MAX_TOTAL_BYTES - 1)
        assert not violations(aggregate(MAX_TOTAL_BYTES - 1), 20, MAX_TOTAL_BYTES + 1)
        repeated = tree_entries(git("mktree", "-z", data=b"".join(
            b"100644 blob " + near + b"\tpart-%02d" % i + b"\0"
            for i in range(11))).decode(), tmp)
        assert total_bytes(repeated) == 11 * (MAX_BYTES - 1)
        assert violations(repeated)
    print("Repository limit boundary tests passed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", default="HEAD")
    parser.add_argument("--transition-base", help="explicit previous canonical Git tree")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    try:
        entries = tree_entries(args.revision)
        base = tree_entries(args.transition_base) if args.transition_base else None
        base_count = len(base) if base is not None else None
        base_bytes = total_bytes(base) if base is not None else None
    except (subprocess.CalledProcessError, ValueError) as exc:
        print(f"Repository tree inspection failed: {exc}", file=sys.stderr)
        return 1
    issues = violations(entries, base_count, base_bytes)
    for issue in issues:
        print(issue, file=sys.stderr)
    largest = max((size or 0 for _, _, size in entries), default=0)
    total = total_bytes(entries)
    strict = len(entries) < MAX_FILES and total < MAX_TOTAL_BYTES
    status = "FAIL" if issues else "STRICT PASS" if strict else "TRANSITION PASS (not final compliance)"
    print(f"Repository limits: {status}; {len(entries)} tracked files; total {total} bytes; largest {largest} bytes; base {base_count} files / {base_bytes} bytes")
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
