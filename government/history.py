#!/usr/bin/env python3
"""Search and verify historical evidence retained in canonical Git history.

The catalog is a readable TSV index, not an external archive. No network
request, runtime state, generated checkout, or mutable Git ref is needed.
"""
import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import sys

CATALOG = "records/history.tsv"
HEADER = "path\tcommit\tsha256\tbytes\tcategory\ttitle"
SHA1 = re.compile(r"[0-9a-f]{40}")
SHA256 = re.compile(r"[0-9a-f]{64}")


def committed_blob(root, ref, path):
    """Return exact regular-file bytes from a named commit, never a worktree."""
    listing = subprocess.check_output(
        ["git", "-C", str(root), "ls-tree", "-z", ref, "--", path])
    if not listing:
        raise FileNotFoundError(path)
    meta, sep, name = listing.rstrip(b"\0").partition(b"\t")
    fields = meta.split()
    if (not sep or name != path.encode("utf-8") or len(fields) != 3
            or fields[0] not in (b"100644", b"100755") or fields[1] != b"blob"):
        raise ValueError("not a regular committed record: " + path)
    return subprocess.check_output(["git", "-C", str(root), "cat-file", "blob",
                                    fields[2].decode("ascii")])


def load(root, ref=None):
    root = pathlib.Path(root)
    if ref is None:
        file = root / CATALOG
        if not file.is_file() or file.is_symlink():
            raise ValueError("missing regular historical catalog")
        raw = file.read_bytes()
    else:
        raw = committed_blob(root, ref, CATALOG)
    lines = raw.decode("utf-8").splitlines()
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


def verify(root, entries, selected=None, visitor=None, ref="HEAD"):
    paths = list(entries) if selected is None else [selected]
    commits = {entries[p][0] for p in paths}
    for commit in commits:
        subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", commit, ref],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        # Check tree modes as well as blob content. A symlink target string
        # is a Git blob too, but is not a regular historical evidence file.
        listing = subprocess.check_output(
            ["git", "-C", str(root), "ls-tree", "-r", "-z", commit, "--", "records"])
        regular = set()
        for item in listing.split(b"\0"):
            if not item:
                continue
            meta, sep, name = item.partition(b"\t")
            mode, kind, oid = meta.split()
            if sep and mode in (b"100644", b"100755") and kind == b"blob":
                regular.add(name)
        for path in paths:
            if entries[path][0] == commit and path.encode("utf-8") not in regular:
                raise ValueError("historical source is not a regular file: " + path)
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



def read_record(root, path, ref="HEAD"):
    """Resolve an explicitly indexed immutable record at a committed revision.

    A current regular blob takes precedence. A missing current path may
    resolve only through the catalog committed at that revision, never
    through mutable worktree bytes, an arbitrary branch, or a local cache.
    Callers must use this only for immutable historical evidence, not as a
    fallback for a current authorization or mutable observation.
    """
    root = pathlib.Path(root)
    pure = pathlib.PurePosixPath(path)
    if (not path.startswith("records/") or str(pure) != path
            or ".." in pure.parts or any(c in path for c in ("\x00", "\n", "\r", "\t", "\\"))):
        raise ValueError("unsafe historical record path")
    ref = subprocess.check_output(["git", "-C", str(root), "rev-parse",
                                   "--verify", ref + "^{commit}"], text=True).strip()
    try:
        return committed_blob(root, ref, path)
    except FileNotFoundError:
        entries = load(root, ref)
        if path not in entries:
            raise FileNotFoundError(path)
        return verify(root, entries, path, ref=ref)



def archived_packet(root, prefix, ref="HEAD"):
    """Read a complete explicitly archived flat evidence packet into memory."""
    root = pathlib.Path(root)
    path = pathlib.PurePosixPath(prefix)
    if (not prefix.startswith("records/") or str(path) != prefix
            or ".." in path.parts or any(c in prefix for c in ("\x00", "\n", "\r", "\t", "\\"))):
        raise ValueError("unsafe historical packet prefix")
    ref = subprocess.check_output(["git", "-C", str(root), "rev-parse",
                                   "--verify", ref + "^{commit}"], text=True).strip()
    entries = load(root, ref)
    selected = {p: row for p, row in entries.items() if p.startswith(prefix + "/")}
    if not selected or any(pathlib.PurePosixPath(p).parent != path for p in selected):
        raise ValueError("absent or non-flat historical packet")
    # A partially retained live packet cannot silently shadow the archive.
    if subprocess.check_output(["git", "-C", str(root), "ls-tree", "-z", ref, "--", prefix]):
        raise ValueError("live and archived packet coexist")
    result = {}
    verify(root, selected, visitor=lambda p, raw: result.update({pathlib.PurePosixPath(p).name: raw}), ref=ref)
    return result


RECOVERY = "records/recovery.json"
RECOVERY_PATHS = {
    "appointments": "records/oversight/appointments.json",
    "cases": "records/oversight/cases.json",
    "intake": "records/founder-intake/checkpoint.json",
    "budget": "records/knowledge/budget-recovery.json",
}


def recovery_section(root, section):
    """Current recovery data only, exact committed regular blob, no fallback."""
    root = pathlib.Path(root)
    if section not in RECOVERY_PATHS:
        raise ValueError("unknown recovery section")
    path = root / RECOVERY
    if not path.is_file() or path.is_symlink():
        raise ValueError("missing regular recovery floor")
    raw = path.read_bytes()
    if raw != committed_blob(root, "HEAD", RECOVERY):
        raise ValueError("recovery floor differs from committed bytes")
    if any((root / old).exists() or (root / old).is_symlink() for old in RECOVERY_PATHS.values()):
        raise ValueError("mixed recovery floor formats")
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate recovery JSON key")
            result[key] = value
        return result

    def reject_nonfinite(value):
        raise ValueError("non-finite recovery JSON value")

    data = json.loads(raw, object_pairs_hook=unique_object,
                      parse_constant=reject_nonfinite)
    if (not isinstance(data, dict) or set(data) != {"schema", "sections"}
            or data["schema"] != "viche-recovery-floor-v1"
            or not isinstance(data["sections"],dict)
            or set(data["sections"]) != set(RECOVERY_PATHS)
            or not all(isinstance(v,dict) for v in data["sections"].values())):
        raise ValueError("invalid recovery floor structure")
    return json.dumps(data["sections"][section],sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")+b"\n"


# Current operating policies are never read via historical fallback.
SECTIONS = ("reporting", "dialogue", "economy", "recovery", "knowledge")


def read_section(town, section):
    if section not in SECTIONS:
        raise ValueError("unknown policy section")
    path = pathlib.Path(town) / "government/INSTITUTIONAL-MANUAL.md"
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
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=("list", "show", "verify", "search", "read", "recovery", "policy"))
    ap.add_argument("query", nargs="?")
    ap.add_argument("--ref", default="HEAD", help="commit for the read command")
    ap.add_argument("--limit", type=int, default=100, help="maximum matching lines displayed by search")
    ap.add_argument("--category", help="restrict list/search to category substring")
    ap.add_argument("--root", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parent.parent)
    args = ap.parse_args()
    try:
        if args.command == "policy":
            sys.stdout.buffer.write(read_section(args.root, args.query))
            return 0
        if args.command == "recovery":
            sys.stdout.buffer.write(recovery_section(args.root,args.query))
            return 0
        if args.command == "read":
            if not args.query:
                raise ValueError("read requires an exact historical path")
            sys.stdout.buffer.write(read_record(args.root, args.query, args.ref))
            return 0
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
