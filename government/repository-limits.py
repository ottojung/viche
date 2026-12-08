#!/usr/bin/env python3
"""Validate actual tracked Git tree entries, not an unpacked working directory.

Strict mode is the permanent acceptance criterion. A supplied base allows
only non-increasing file counts while migrating a legacy oversized tree.
"""
import argparse
import subprocess
import sys
import tempfile

MAX_BYTES = 1_000_000  # strictly less than one decimal MB
MAX_FILES = 100       # strictly less than one hundred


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


def violations(entries, base_count=None):
    issues = []
    for path, kind, size in entries:
        if kind != b"blob" or size is None:
            issues.append(f"{path!r}: non-blob entry; external Git submodules are not self-contained")
        elif size >= MAX_BYTES:
            issues.append(f"{path!r}: {size} bytes (must be < {MAX_BYTES})")
    count = len(entries)
    if count >= MAX_FILES and (base_count is None or base_count < MAX_FILES or count > base_count):
        issues.append(f"{count} tracked files (must be < {MAX_FILES}; migration base={base_count})")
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
        base_count = len(tree_entries(args.transition_base)) if args.transition_base else None
    except (subprocess.CalledProcessError, ValueError) as exc:
        print(f"Repository tree inspection failed: {exc}", file=sys.stderr)
        return 1
    issues = violations(entries, base_count)
    for issue in issues:
        print(issue, file=sys.stderr)
    largest = max((size or 0 for _, _, size in entries), default=0)
    status = "FAIL" if issues else "STRICT PASS" if len(entries) < MAX_FILES else "TRANSITION PASS (not final compliance)"
    print(f"Repository limits: {status}; {len(entries)} tracked files; largest {largest} bytes; base {base_count}")
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
