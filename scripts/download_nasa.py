"""Download the NASA-linked archive; extract only four pilot MAT files."""
from pathlib import Path
import hashlib
import io
import json
import shutil
import urllib.request
import zipfile
from datetime import datetime, timezone

URL = "https://phm-datasets.s3.amazonaws.com/NASA/5.+Battery+Data+Set.zip"
CELLS = {"B0005.mat", "B0006.mat", "B0007.mat", "B0018.mat"}


def extract_selected(archive, output, found, depth=0):
    if depth > 3:
        raise ValueError("Unexpected archive nesting")
    for entry in archive.infolist():
        name = Path(entry.filename).name
        if name in CELLS:
            if name in found:
                raise ValueError(f"Duplicate file: {name}")
            if entry.file_size > 100_000_000:
                raise ValueError("Unexpected MAT size")
            # Never extract arbitrary archive paths.
            with archive.open(entry) as src, (output / name).open("wb") as dest:
                shutil.copyfileobj(src, dest)
            found.add(name)
        elif name.lower().endswith(".zip"):
            if entry.file_size > 300_000_000:
                raise ValueError("Unexpected inner archive size")
            with zipfile.ZipFile(io.BytesIO(archive.read(entry))) as nested:
                extract_selected(nested, output, found, depth+1)


def main():
    root = Path("data/raw")
    root.mkdir(parents=True, exist_ok=True)
    path = root / "nasa-battery.zip"
    if not path.exists():
        partial = path.with_suffix(".part")
        with urllib.request.urlopen(URL, timeout=60) as src, partial.open("wb") as dest:
            shutil.copyfileobj(src, dest)
        partial.replace(path)
    output = root / "nasa"
    output.mkdir(exist_ok=True)
    found = set()
    with zipfile.ZipFile(path) as archive:
        extract_selected(archive, output, found)
    if found != CELLS:
        raise ValueError(f"Missing cells: {CELLS-found}")
    with path.open("rb") as stream:
        h = hashlib.file_digest(stream, "sha256").hexdigest()
    manifest = {"url": URL, "retrieved_at": datetime.now(timezone.utc).isoformat(),
                "sha256": h, "bytes": path.stat().st_size, "extracted": sorted(found),
                "citation": "B. Saha and K. Goebel (2007), Battery Data Set, NASA PCoE"}
    (root / "nasa-source.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
