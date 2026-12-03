"""Small pinned research checkout; public Outside sources remain in Git."""
import re
from pathlib import Path

from . import gitctl

OUTSIDE = "lean/PEqualNP/Outside/"
PATTERNS = ("/*", "!/" + OUTSIDE)
MODULE = re.compile(r"PEqualNP\.Outside\.[A-Za-z0-9_.]+")


def required(mirror, base, imports):
    """Include explicitly allowed Outside modules and their Outside imports."""
    pending = list(imports or ())
    seen = set()
    while pending:
        module = pending.pop()
        if not isinstance(module, str) or not MODULE.fullmatch(module):
            continue
        path = "lean/" + module.replace(".", "/") + ".lean"
        if path in seen:
            continue
        src = gitctl.run(["git", "--git-dir=" + mirror, "show", base + ":" + path]).stdout
        seen.add(path)
        for line in src.splitlines():
            if line.startswith("import "):
                pending.extend(line.split()[1:])
    return sorted(seen)


def default_cones(mirror, base):
    """Represent the same complement-of-Outside selection as directory cones.

    Git cone mode includes files in the parents of selected directories.
    Select every sibling of each ancestor of Outside, but never Outside.
    A sibling at the deepest level ensures that parent's files are included.
    On unfamiliar trees, fall back to the original file-pattern selection.
    """
    parts = OUTSIDE.rstrip("/").split("/")
    result = []
    for i, part in enumerate(parts):
        prefix = "/".join(parts[:i])
        ref = base + (":" + prefix if prefix else "")
        dirs = gitctl.run(["git", "--git-dir=" + mirror, "ls-tree", "-d",
                           "--name-only", "-z", ref]).stdout.split("\0")
        dirs = [d for d in dirs if d]
        if part not in dirs or any(not re.fullmatch(r"[a-zA-Z0-9_.-]+", d)
                                   or d in (".", "..") for d in dirs):
            return None
        siblings = [d for d in dirs if d != part]
        if i == len(parts) - 1 and not siblings:
            return None
        result.extend("/".join([*parts[:i], d]) for d in siblings)
    return sorted(result)


def configure_sparse(mirror, path, base, imports):
    """Use a sparse index for the common no-Outside-import case."""
    needed = required(mirror, base, imports)
    roots = default_cones(mirror, base) if not needed else None
    if roots:
        gitctl.run(["git", "sparse-checkout", "set", "--cone",
                    "--sparse-index", *roots], cwd=path)
    else:
        patterns = [*PATTERNS, *("/" + f for f in needed)]
        gitctl.run(["git", "sparse-checkout", "set", "--no-cone",
                    "--no-sparse-index", *patterns], cwd=path)


def ensure_output_dir(path):
    """Retain legacy output directory only for file-level sparse worktrees.

    A present excluded directory causes Git to expand the sparse index,
    even if the directory is empty. Researchers create it on demand.
    """
    cone = gitctl.run(["git", "config", "--get", "core.sparseCheckoutCone"],
                      cwd=path, check=False).stdout.strip()
    if cone != "true":
        (path / OUTSIDE).mkdir(parents=True, exist_ok=True)


def create(mirror, path, base, imports):
    """Do not expand the huge proof corpus even temporarily."""
    path = Path(path)
    gitctl.run(["git", "--git-dir=" + mirror, "worktree", "add",
                "--detach", "--no-checkout", str(path), base])
    configure_sparse(mirror, path, base, imports)
    # This is exclusively the freshly created, never dispatched checkout.
    gitctl.run(["git", "reset", "--hard", base], cwd=path)
    ensure_output_dir(path)


def restore_incomplete(mirror, path, base, imports):
    """Only resume a marked initialization; refuse any unexpected local content."""
    path = Path(path)
    if not (path / ".git").is_file():
        create(mirror, path, base, imports)
        return
    head = gitctl.run(["git", "rev-parse", "HEAD"], cwd=path).stdout.strip()
    if head != base:
        raise gitctl.GitError("incomplete checkout has unexpected HEAD")
    # Incomplete initialization may have an empty or partially populated index.
    # Refuse to reset if a non-Git file is present, unless the checkout is already
    # fully initialized and clean. Never reset an existing researcher's work.
    files = [p for p in path.rglob("*") if p != path / ".git"
             and (p.is_file() or p.is_symlink())]
    status = gitctl.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=path).stdout
    if files:
        if status or not (path / "lean/lean-toolchain").is_file():
            raise gitctl.GitError("incomplete checkout contains local files; inspect manually")
    else:
        configure_sparse(mirror, path, base, imports)
        gitctl.run(["git", "reset", "--hard", base], cwd=path)
    ensure_output_dir(path)
