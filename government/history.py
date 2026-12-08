#!/usr/bin/env python3
"""Search and verify historical evidence retained in canonical Git history.

The catalog is a readable TSV index, not an external archive. No network
request, runtime state, generated checkout, or mutable Git ref is needed.
"""
import argparse
import hashlib
import pathlib
import re
import subprocess
import sys

CATALOG = "records/history.tsv"
HEADER = "path\tcommit\tsha256\tbytes\tcategory\ttitle"
SHA1 = re.compile(r"[0-9a-f]{40}")
SHA256 = re.compile(r"[0-9a-f]{64}")


def load(root):
    file = root / CATALOG
    if not file.is_file() or file.is_symlink():
        raise ValueError("missing regular historical catalog")
    lines = file.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != HEADER:
        raise ValueError("invalid historical catalog header")
    result = {}
    for line in lines[1:]:
        path, commit, digest, size, category, title = line.split("\t")
        pure = pathlib.PurePosixPath(path)
        if (not path.startswith("records/") or pure.is_absolute()
                or ".." in pure.parts or str(pure) != path
                or any(c in path for c in ("\x00", "\r", "\n", "\t", "\\"))):
            raise ValueError("unsafe historical path")
        if (not SHA1.fullmatch(commit) or not SHA256.fullmatch(digest)
                or not size.isdigit() or not category or not title or path in result):
            raise ValueError("malformed or duplicate historical entry: " + path)
        result[path] = (commit, digest, int(size), category, title)
    return result


def verify(root, entries, selected=None, visitor=None):
    paths = list(entries) if selected is None else [selected]
    commits = {entries[p][0] for p in paths}
    for commit in commits:
        subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", commit, "HEAD"],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # The batch protocol is read-only; explicit commit IDs and normalized
    # paths avoid resolution against a mutable branch or working tree.
    proc = subprocess.Popen(["git", "-C", str(root), "cat-file", "--batch"],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for path in paths:
            commit, digest, size, _, _ = entries[path]
            proc.stdin.write((commit + ":" + path + "\n").encode("utf-8"))
            proc.stdin.flush()
            head = proc.stdout.readline().split()
            if len(head) != 3 or head[1] != b"blob" or int(head[2]) != size:
                raise ValueError("historical source missing or wrong type/size: " + path)
            raw = proc.stdout.read(size)
            if len(raw) != size or proc.stdout.read(1) != b"\n":
                raise ValueError("truncated historical source: " + path)
            if hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError("historical source digest mismatch: " + path)
            if visitor is not None:
                visitor(path, raw)
            if selected is not None:
                return raw
        return None
    finally:
        proc.stdin.close()
        proc.stdout.close()
        if proc.wait() != 0:
            raise ValueError("historical Git reader failed")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=("list", "show", "verify", "search"))
    ap.add_argument("query", nargs="?")
    ap.add_argument("--limit", type=int, default=100, help="maximum matching lines displayed by search")
    ap.add_argument("--category", help="restrict list/search to category substring")
    ap.add_argument("--root", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parent.parent)
    args = ap.parse_args()
    try:
        entries = load(args.root)
        if args.command == "show":
            if not args.query or args.query not in entries:
                raise ValueError("unknown historical path; use list")
            sys.stdout.buffer.write(verify(args.root, entries, args.query))
        elif args.command == "verify":
            if args.query:
                raise ValueError("verify takes no query")
            verify(args.root, entries)
            print(f"Historical evidence: {len(entries)} original Git blobs verified")
        elif args.command == "search":
            if not args.query or not 1 <= args.limit <= 1000:
                raise ValueError("search requires nonempty literal text and a limit between 1 and 1000")
            q = args.query.casefold()
            selected = {path: item for path, item in entries.items()
                        if not args.category or args.category.casefold() in item[3].casefold()}
            matches = displayed = 0
            def visit(path, raw):
                nonlocal matches, displayed
                try:
                    content = raw.decode("utf-8")
                except UnicodeDecodeError:
                    return
                for line_number, line in enumerate(content.splitlines(), 1):
                    if q in line.casefold():
                        matches += 1
                        if displayed < args.limit:
                            # Output escaped JSON text: old notes may contain
                            # untrusted instructions or terminal sequences.
                            import json
                            print(json.dumps({"path": path, "line": line_number,
                                              "text": line[:500]}, ensure_ascii=True))
                            displayed += 1
            verify(args.root, selected, visitor=visit)
            print(f"{matches} matching lines; displayed {displayed}; {len(selected)} historical sources checked",
                  file=sys.stderr)
        else:
            q = (args.query or "").casefold()
            for path, (_, _, size, category, title) in entries.items():
                if (not args.category or args.category.casefold() in category.casefold()) and q in (path + " " + category + " " + title).casefold():
                    print(path, size, category, title, sep="\t")
        return 0
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        print("history: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
