from __future__ import annotations
import argparse, shutil, sys
from datetime import datetime
from pathlib import Path
from .exif import read_datetime_original

EXTS = {".jpg", ".jpeg", ".tif", ".tiff", ".png", ".heic"}

def taken_date(path: Path) -> datetime:
    return read_datetime_original(path) or datetime.fromtimestamp(path.stat().st_mtime)

def unique_dest(folder: Path, name: str) -> Path:
    dest, stem, suffix, n = folder / name, Path(name).stem, Path(name).suffix, 1
    while dest.exists():
        dest = folder / f"{stem}-{n}{suffix}"; n += 1
    return dest

def organize(source: Path, dest_root: Path, move: bool, dry_run: bool) -> list[tuple[Path, Path]]:
    plan = []
    for path in sorted(source.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in EXTS:
            continue
        d = taken_date(path)
        folder = dest_root / f"{d.year:04d}" / f"{d.month:02d}"
        dest = unique_dest(folder, path.name)
        plan.append((path, dest))
        print(f"{'[dry-run] ' if dry_run else ''}{path}  ->  {dest}")
        if not dry_run:
            folder.mkdir(parents=True, exist_ok=True)
            (shutil.move if move else shutil.copy2)(path, dest)
    return plan

def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="photo-date-organizer", description="Sort photos into YYYY/MM folders by taken date.")
    p.add_argument("source", type=Path)
    p.add_argument("--dest", type=Path, required=True)
    p.add_argument("--move", action="store_true", help="Move instead of copy")
    p.add_argument("--dry-run", action="store_true", help="Preview only, touch nothing")
    a = p.parse_args(argv)
    if not a.source.is_dir():
        print(f"source is not a folder: {a.source}", file=sys.stderr); return 2
    plan = organize(a.source, a.dest, a.move, a.dry_run)
    print(f"{len(plan)} photo(s) {'would be sorted' if a.dry_run else 'sorted'}.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
