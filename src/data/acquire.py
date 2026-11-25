"""Ham veri edinme ve doğrulama.

``data_manifest.csv`` her indirilebilir dosyayı (kaynak URL, beklenen boyut, SHA-256)
listeler. Ham veri depoya eklenmez; bu modül manifestten tekrarlanabilir biçimde indirir
ve doğrular.

Kullanım::

    python -m src.data.acquire list
    python -m src.data.acquire download --dataset nasa calce
    python -m src.data.acquire verify
    python -m src.data.acquire extract --dataset nasa calce

Severson batch dosyaları toplam ~8,3 GB'tır; yalnızca açıkça istenirse indirilir
(``--dataset severson``).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
import sys
import urllib.request
import zipfile
from dataclasses import dataclass, fields
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST = REPO_ROOT / "data_manifest.csv"
DEFAULT_DATA_ROOT = REPO_ROOT / "data" / "raw"
CHUNK = 1 << 20
USER_AGENT = "ev-battery-soh-rul/0.1 (+research; reproducible download)"


@dataclass
class ManifestEntry:
    dataset: str
    file_id: str
    kind: str  # download | member
    parent: str  # member ise içinde bulunduğu arşivin file_id'si
    relpath: str  # data/raw/ altına göre yol
    url: str
    size_bytes: str
    sha256: str
    cells: str  # ';' ile ayrılmış hücre kimlikleri
    accessed_utc: str
    notes: str

    @property
    def size(self) -> int | None:
        return int(self.size_bytes) if self.size_bytes else None


def read_manifest(path: str | Path = DEFAULT_MANIFEST) -> list[ManifestEntry]:
    with open(path, encoding="utf-8", newline="") as f:
        return [ManifestEntry(**row) for row in csv.DictReader(f)]


def write_manifest(entries: list[ManifestEntry], path: str | Path) -> None:
    names = [f.name for f in fields(ManifestEntry)]
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=names, lineterminator="\n")
        w.writeheader()
        for e in entries:
            w.writerow({n: getattr(e, n) for n in names})


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


def check_file(entry: ManifestEntry, data_root: Path) -> tuple[str, str]:
    """(durum, açıklama) döndürür. Durumlar: ok, missing, size_mismatch, hash_mismatch, unverified."""
    path = data_root / entry.relpath
    if not path.is_file():
        return "missing", str(path)
    actual_size = path.stat().st_size
    if entry.size is not None and actual_size != entry.size:
        return "size_mismatch", f"beklenen {entry.size}, bulunan {actual_size}"
    if not entry.sha256:
        return "unverified", f"manifestte SHA-256 yok; hesaplanan {sha256_file(path)}"
    actual = sha256_file(path)
    if actual != entry.sha256:
        return "hash_mismatch", f"beklenen {entry.sha256[:12]}…, bulunan {actual[:12]}…"
    return "ok", ""


def download(entry: ManifestEntry, data_root: Path, force: bool = False) -> Path:
    dest = data_root / entry.relpath
    if dest.is_file() and not force:
        status, _ = check_file(entry, data_root)
        if status in ("ok", "unverified"):
            print(f"[atla] {entry.file_id}: zaten var ({status})")
            return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(entry.url, headers={"User-Agent": USER_AGENT})
    print(f"[indir] {entry.file_id} ← {entry.url}")
    h = hashlib.sha256()
    with urllib.request.urlopen(req, timeout=60) as resp, open(tmp, "wb") as out:
        total = int(resp.headers.get("Content-Length") or 0)
        done = 0
        for chunk in iter(lambda: resp.read(CHUNK), b""):
            out.write(chunk)
            h.update(chunk)
            done += len(chunk)
            if total:
                print(f"\r  {done / 1e6:8.1f} / {total / 1e6:.1f} MB", end="", file=sys.stderr)
        print(file=sys.stderr)
    actual = h.hexdigest()
    if entry.sha256 and actual != entry.sha256:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(
            f"{entry.file_id}: SHA-256 uyuşmuyor (beklenen {entry.sha256}, gelen {actual}). "
            "Kaynak dosya değişmiş olabilir; manifesti güncellemeden önce inceleyin."
        )
    tmp.replace(dest)
    if not entry.sha256:
        print(f"  [bilgi] manifestte SHA-256 yok; hesaplanan: {actual}")
    return dest


def extract(entries: list[ManifestEntry], data_root: Path) -> None:
    """``member`` satırlarını üst arşivlerinden çıkarır (iç içe zip desteklenir)."""
    by_id = {e.file_id: e for e in entries}
    for e in entries:
        if e.kind != "member":
            continue
        dest = data_root / e.relpath
        if dest.is_file() and check_file(e, data_root)[0] == "ok":
            continue
        parent = by_id[e.parent]
        archive = data_root / parent.relpath
        if not archive.is_file():
            raise FileNotFoundError(f"{e.file_id}: üst arşiv yok ({archive}). Önce indirin/çıkarın.")
        member_name = e.notes.split("arsiv_ici=", 1)[1].split(";", 1)[0] if "arsiv_ici=" in e.notes else Path(e.relpath).name
        with zipfile.ZipFile(archive) as zf:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(member_name) as src, open(dest, "wb") as out:
                shutil.copyfileobj(src, out, CHUNK)
        status, msg = check_file(e, data_root)
        if status not in ("ok", "unverified"):
            raise RuntimeError(f"{e.file_id}: çıkarılan dosya doğrulanamadı: {status} {msg}")
        print(f"[çıkar] {e.file_id} → {dest.relative_to(data_root)} ({status})")


def inventory(entries: list[ManifestEntry], data_root: Path) -> dict[str, dict[str, int]]:
    """Veri seti başına beklenen ve yerelde doğrulanmış hücre sayıları.

    "Analizde kullanılabilir" hücre sayısı burada değil, adaptörlerin kalite kontrolünden
    sonra (#5–#7) raporlanır; çünkü bu karar dosyanın varlığına değil içeriğine bağlıdır.
    """
    out: dict[str, dict[str, int]] = {}
    for e in entries:
        ids = [c for c in e.cells.split(";") if c]
        if not ids:
            continue
        row = out.setdefault(e.dataset, {"expected_cells": 0, "present_cells": 0})
        row["expected_cells"] += len(ids)
        if check_file(e, data_root)[0] in ("ok", "unverified"):
            row["present_cells"] += len(ids)
    return out


def _select(entries: list[ManifestEntry], datasets: list[str] | None) -> list[ManifestEntry]:
    return [e for e in entries if not datasets or e.dataset in datasets]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m src.data.acquire")
    p.add_argument("command", choices=["list", "download", "verify", "extract", "inventory"])
    p.add_argument("--dataset", nargs="*", help="nasa, calce, severson (varsayılan: nasa calce)")
    p.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    p.add_argument("--data-root", default=str(DEFAULT_DATA_ROOT))
    p.add_argument("--force", action="store_true")
    args = p.parse_args(argv)

    entries = read_manifest(args.manifest)
    data_root = Path(args.data_root)
    datasets = args.dataset if args.dataset is not None else ["nasa", "calce"]
    selected = _select(entries, datasets)

    if args.command == "list":
        for e in selected:
            size = f"{e.size / 1e6:9.1f} MB" if e.size else "        ? MB"
            print(f"{e.dataset:9s} {e.kind:8s} {size}  {e.relpath}")
        return 0

    if args.command == "download":
        for e in selected:
            if e.kind == "download":
                download(e, data_root, force=args.force)
        print(f"Erişim zamanı (UTC): {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
        return 0

    if args.command == "inventory":
        inv = inventory(selected, data_root)
        print(f"{'veri seti':10s} {'beklenen':>9s} {'yerelde':>8s}")
        for ds in datasets:
            row = inv.get(ds)
            if row:
                print(f"{ds:10s} {row['expected_cells']:9d} {row['present_cells']:8d}")
            else:
                print(f"{ds:10s} {'—':>9s} {'—':>8s}  (hücre kimlikleri dosya içinden okunur; bkz. docs/data_sources.md)")
        return 0

    if args.command == "extract":
        extract(_select(entries, datasets), data_root)
        return 0

    # verify
    bad = 0
    for e in selected:
        status, msg = check_file(e, data_root)
        bad += status not in ("ok", "unverified")
        print(f"[{status:13s}] {e.file_id} {msg}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
