"""Build dist/doubletake-<version>.ankiaddon from the doubletake/ folder.

The zip holds the folder's contents, not the folder itself, and leaves out
caches and meta.json (each user's personal settings), as AnkiWeb requires.
"""
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "doubletake"
SKIP_DIRS = {"__pycache__"}
SKIP_FILES = {"meta.json"}


def main() -> None:
    manifest = json.loads((SRC / "manifest.json").read_text(encoding="utf-8"))
    out = ROOT / "dist" / f"doubletake-{manifest['human_version']}.ankiaddon"
    out.parent.mkdir(exist_ok=True)

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(SRC.rglob("*")):
            rel = path.relative_to(SRC)
            if (path.is_dir() or SKIP_DIRS & set(rel.parts)
                    or rel.name in SKIP_FILES or path.suffix == ".pyc"):
                continue
            z.write(path, rel.as_posix())

    print(f"Built {out}")
    with zipfile.ZipFile(out) as z:
        for name in z.namelist():
            print("  ", name)


if __name__ == "__main__":
    main()
