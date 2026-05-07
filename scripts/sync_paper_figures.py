#!/usr/bin/env python3
"""Sync figures/paper/ into the Overleaf submodule at docs/-NeurIPS-2026-StratagemBench/fig/."""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "figures" / "paper"
DST_DIR = REPO_ROOT / "docs" / "-NeurIPS-2026-StratagemBench" / "fig"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def iter_source_files(src: Path):
    for p in sorted(src.rglob("*")):
        if p.is_file():
            yield p


def matches_any(rel: Path, patterns: list[str]) -> bool:
    if not patterns:
        return True
    s = str(rel)
    return any(fnmatch.fnmatch(s, pat) or fnmatch.fnmatch(rel.name, pat) for pat in patterns)


def classify(src_file: Path, dst_file: Path) -> str:
    if not dst_file.exists():
        return "NEW"
    return "SAME" if sha256(src_file) == sha256(dst_file) else "MODIFIED"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--apply", action="store_true", help="actually copy files (default: dry-run)")
    p.add_argument("--only", nargs="+", default=[], metavar="PATTERN",
                   help="glob patterns to restrict which files are synced")
    p.add_argument("-v", "--verbose", action="store_true",
                   help="list every SAME file instead of collapsing to a count")
    args = p.parse_args()

    if not SRC_DIR.is_dir():
        print(f"error: source dir not found: {SRC_DIR}", file=sys.stderr)
        return 2
    if not DST_DIR.is_dir():
        print(f"error: destination dir not found: {DST_DIR}", file=sys.stderr)
        print("       (is the submodule checked out?)", file=sys.stderr)
        return 2

    new, modified, same = [], [], []
    for src_file in iter_source_files(SRC_DIR):
        rel = src_file.relative_to(SRC_DIR)
        if not matches_any(rel, args.only):
            continue
        dst_file = DST_DIR / rel
        status = classify(src_file, dst_file)
        (new if status == "NEW" else modified if status == "MODIFIED" else same).append((rel, src_file, dst_file))

    for rel, _, _ in new:
        print(f"NEW       {rel}")
    for rel, _, _ in modified:
        print(f"MODIFIED  {rel}")
    if args.verbose:
        for rel, _, _ in same:
            print(f"SAME      {rel}")
    elif same:
        print(f"SAME      {len(same)} files unchanged")

    print("---")
    print(f"Summary: {len(new)} new, {len(modified)} modified, {len(same)} unchanged")

    if not args.apply:
        if new or modified:
            print("(dry-run — pass --apply to copy)")
        return 0

    copied = 0
    for _, src_file, dst_file in new + modified:
        dst_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_file, dst_file)
        copied += 1
    print(f"Copied {copied} files into {DST_DIR.relative_to(REPO_ROOT)}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
