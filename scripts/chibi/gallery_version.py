"""Add one version to a generation of the moderators' chibi gallery, copy it to every folder an API reads, and keep
only the latest versions made on this machine.

    python3 scripts/chibi/gallery_version.py GENERATION VERSION SRC_DIR --label TEXT [--note TEXT]
        [--metric "Label=value" ...] [--keep 3] [--owner DIR] [--out apps/api/chibi-gallery] [--no-mirror]

SRC_DIR holds the version's files: `boy.glb` (the model) and the images of `IMAGES` (those present are taken, in
that order). Use it when the generation's private sources are not all on this machine: `build_gallery.py` rebuilds
whole generations from them and would drop every version whose sources are gone.

Every gallery folder an API reads (`build_gallery.api_gallery_dirs`: environment, `apps/api/.env`, running API
processes; on the owner's laptop `apps/api/.data/chibi-gallery`) gets the version and the manifest: a version added
only to `apps/api/chibi-gallery` does not exist for that API, and `/chibi?version=...` falls back to its latest.

Keep (owner rule, 2026-12-17: the disk fills up): the versions not committed to git are pruned to the `--keep`
latest, in every gallery folder, and so are the owner's `parties-v<N>` folders under `--owner`.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_gallery import ROOT, api_gallery_dirs  # noqa: E402

IMAGES = [("avant_apres.png", "Before (top) | after (bottom), collar close, colour"),
          ("collar_close.png", "Collar, close, four angles"),
          ("axis_front.png", "Front on the Y-Z grid: photo | model | outlines"),
          ("axis_profile.png", "Profile on the X-Z grid: photo | model | outlines"),
          ("neck.png", "Neck and collar from six angles, colour and clay"),
          ("body.png", "Body from six angles, colour and clay"),
          ("turnaround.png", "Every angle")]


def version_number(vid: str) -> int:
    m = re.search(r"(\d+)$", vid)
    return int(m.group(1)) if m else -1


def committed_versions(gen_dir: Path) -> set[str]:
    """Version folders git tracks (never pruned: the committed gallery ships to production)."""
    try:
        out = subprocess.run(["git", "ls-files", str(gen_dir)], cwd=ROOT, capture_output=True, text=True,
                             check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return set()
    rel = gen_dir.resolve().relative_to(ROOT) if gen_dir.resolve().is_relative_to(ROOT) else None
    names = set()
    for line in out.splitlines():
        parts = Path(line).parts
        if rel is not None and len(parts) > len(rel.parts) + 1:
            names.add(parts[len(rel.parts)])
    return names


def add_version(gen_dir: Path, vid: str, src: Path, label: str, note: str, metrics: list[tuple[str, str]]) -> None:
    manifest_path = gen_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    shutil.rmtree(gen_dir / vid, ignore_errors=True)
    (gen_dir / vid).mkdir(parents=True)
    model = None
    if (src / "boy.glb").is_file():
        model = "00-boy.glb"
        shutil.copyfile(src / "boy.glb", gen_dir / vid / model)
    images = []
    for i, (name, caption) in enumerate(IMAGES, 1):
        if (src / name).is_file():
            dst = f"{i:02d}-{name}"
            shutil.copyfile(src / name, gen_dir / vid / dst)
            images.append({"file": dst, "caption": caption})
    entry = {"id": vid, "label": label, "note": note, "model": model, "images": images,
             "metrics": [{"label": k, "value": v} for k, v in metrics], "yaw": 0}
    manifest["versions"] = [v for v in manifest["versions"] if v["id"] != vid] + [entry]
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def prune_gallery(gen_dir: Path, keep: int, protected: set[str]) -> list[str]:
    """Drop the oldest untracked versions past `keep` (folder and manifest entry); returns their ids."""
    manifest_path = gen_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    local = sorted((v["id"] for v in manifest["versions"] if v["id"] not in protected), key=version_number)
    drop = local[:-keep] if keep > 0 else local
    manifest["versions"] = [v for v in manifest["versions"] if v["id"] not in drop]
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    for vid in drop:
        shutil.rmtree(gen_dir / vid, ignore_errors=True)
    return drop


def prune_owner(owner: Path, keep: int, prefix: str = "parties-v") -> list[Path]:
    """Drop the oldest `<prefix><N>` folders past `keep`."""
    dirs = sorted((d for d in owner.glob(prefix + "*") if d.is_dir()), key=lambda d: version_number(d.name))
    drop = dirs[:-keep] if keep > 0 else dirs
    for d in drop:
        shutil.rmtree(d)
    return drop


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("generation")
    ap.add_argument("version")
    ap.add_argument("src", type=Path)
    ap.add_argument("--label", required=True)
    ap.add_argument("--note", default="")
    ap.add_argument("--metric", action="append", default=[], help='"Label=value"')
    ap.add_argument("--keep", type=int, default=3, help="untracked versions kept per gallery folder (0 = no prune)")
    ap.add_argument("--owner", type=Path, help="owner's folder of parties-v<N> outputs, pruned to --keep")
    ap.add_argument("--out", type=Path, default=ROOT / "apps/api/chibi-gallery")
    ap.add_argument("--no-mirror", action="store_true")
    args = ap.parse_args()
    metrics = [tuple(m.split("=", 1)) for m in args.metric if "=" in m]
    out = args.out.resolve()
    targets = [out] + ([] if args.no_mirror else [d for d in api_gallery_dirs() if d != out])
    protected = committed_versions(out / args.generation)
    for target in targets:
        gen_dir = target / args.generation
        if not (gen_dir / "manifest.json").is_file():
            print(f"{target}: no {args.generation}/manifest.json, skipped", file=sys.stderr)
            continue
        add_version(gen_dir, args.version, args.src, args.label, args.note, metrics)
        dropped = prune_gallery(gen_dir, args.keep, protected) if args.keep > 0 else []
        print(f"{gen_dir}: added {args.version}" + (f", pruned {', '.join(dropped)}" if dropped else ""))
    if args.owner and args.keep > 0:
        for d in prune_owner(args.owner, args.keep):
            print(f"pruned {d}")


if __name__ == "__main__":
    main()
