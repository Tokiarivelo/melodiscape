"""Keep one copy of each heavy file of the chibi generations.

    python3 scripts/chibi/dedupe_references.py [--check]

The gallery (`apps/api/chibi-gallery`, shipped in the API image) holds the same models and pictures as the sources
(`.kiro/skills/chibi-figure/references`). Each source whose bytes are those of a gallery file becomes a relative link
to it, so every path still opens; two equal sources become one file and one link. Files are compared byte by byte
before anything is replaced, and the gallery itself is never touched. Code and small files are left alone: a script
run through a link would look for its modules in the other folder.

`--check` changes nothing and exits 1 when a copy or a link that leads nowhere is found.
"""

import argparse
import filecmp
import os
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REFS = ROOT / ".kiro/skills/chibi-figure/references"
GALLERY = ROOT / "apps/api/chibi-gallery"
SMALLEST = 16 * 1024
CODE = {".py", ".json", ".md", ".sh", ".mjs", ".js"}


def _rank(path: Path, refs: Path) -> tuple[bool, bool, int, str]:
    """The copy to keep first: the gallery's, then a finished `model/`, then the one nearest the top."""
    inside = path.is_relative_to(refs)
    return inside, "model" not in path.parts, len(path.parts), str(path)


def copies(refs: Path, gallery: Path) -> list[tuple[Path, Path]]:
    """(copy, file to keep) for each source that repeats another file, byte for byte."""
    by_size: dict[int, list[Path]] = defaultdict(list)
    for folder in (gallery, refs):
        for path in folder.rglob("*"):
            if path.is_file() and not path.is_symlink() and path.suffix not in CODE:
                size = path.stat().st_size
                if size >= SMALLEST:
                    by_size[size].append(path)
    found = []
    for same_size in by_size.values():
        kept: list[Path] = []
        for path in sorted(same_size, key=lambda p: _rank(p, refs)):
            twin = next((k for k in kept if filecmp.cmp(k, path, shallow=False)), None)
            if twin is None:
                kept.append(path)
            elif path.is_relative_to(refs):
                found.append((path, twin))
    return sorted(found)


def broken(refs: Path) -> list[Path]:
    return sorted(p for p in refs.rglob("*") if p.is_symlink() and not p.exists())


def link(copy: Path, keep: Path) -> None:
    """Put a relative link where `copy` was, in one step: the path is never missing."""
    fresh = copy.with_name(f".{copy.name}.link")
    fresh.symlink_to(os.path.relpath(keep, copy.parent))
    fresh.replace(copy)


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="change nothing; exit 1 when there is something to do")
    args = ap.parse_args()
    lost, found = broken(REFS), copies(REFS, GALLERY)
    for path in lost:
        print(f"leads nowhere: {path.relative_to(ROOT)} -> {os.readlink(path)}", file=sys.stderr)
    size = sum(c.stat().st_size for c, _ in found)
    if not args.check:
        for copy, keep in found:
            link(copy, keep)
    print(f"{len(found)} copies, {size / 1e6:.0f} MB{' to remove' if args.check else ' removed'}; {len(lost)} broken links")
    return 1 if lost or (args.check and found) else 0


if __name__ == "__main__":
    sys.exit(main())
