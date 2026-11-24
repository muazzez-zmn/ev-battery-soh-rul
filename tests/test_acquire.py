import hashlib
import zipfile

import pytest

from src.data.acquire import (
    DEFAULT_MANIFEST,
    ManifestEntry,
    check_file,
    download,
    extract,
    inventory,
    read_manifest,
    write_manifest,
)


def _entry(**kw) -> ManifestEntry:
    base = dict(dataset="toy", file_id="toy_zip", kind="download", parent="", relpath="toy/a.zip",
                url="", size_bytes="", sha256="", cells="", accessed_utc="", notes="")
    base.update(kw)
    return ManifestEntry(**base)


@pytest.fixture
def toy_archive(tmp_path):
    """İçinde iç içe bir zip ve hücre dosyası olan küçük bir arşiv (NASA yapısını taklit eder)."""
    src = tmp_path / "src"
    src.mkdir()
    inner = src / "inner.zip"
    with zipfile.ZipFile(inner, "w") as zf:
        zf.writestr("B0001.mat", b"cell-bytes")
    outer = src / "outer.zip"
    with zipfile.ZipFile(outer, "w") as zf:
        zf.write(inner, "Set/inner.zip")
    sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
    entries = [
        _entry(file_id="outer", relpath="toy/outer.zip", url=outer.as_uri(),
               size_bytes=str(outer.stat().st_size), sha256=sha(outer.read_bytes())),
        _entry(file_id="inner", kind="member", parent="outer", relpath="toy/inner.zip",
               size_bytes=str(inner.stat().st_size), sha256=sha(inner.read_bytes()),
               notes="arsiv_ici=Set/inner.zip"),
        _entry(file_id="B0001", kind="member", parent="inner", relpath="toy/cells/B0001.mat",
               size_bytes="10", sha256=sha(b"cell-bytes"), cells="B0001"),
    ]
    return entries, tmp_path / "raw"


def test_download_extract_verify_roundtrip(toy_archive):
    entries, root = toy_archive
    download(entries[0], root)
    assert check_file(entries[0], root)[0] == "ok"
    extract(entries, root)
    assert [check_file(e, root)[0] for e in entries] == ["ok", "ok", "ok"]


def test_hash_mismatch_is_rejected(toy_archive):
    entries, root = toy_archive
    entries[0].sha256 = "0" * 64
    with pytest.raises(RuntimeError, match="SHA-256"):
        download(entries[0], root)
    assert not (root / entries[0].relpath).exists()


def test_missing_and_unverified_status(toy_archive, tmp_path):
    entries, root = toy_archive
    assert check_file(entries[0], root)[0] == "missing"
    download(entries[0], root)
    entries[0].sha256 = ""
    assert check_file(entries[0], root)[0] == "unverified"


def test_manifest_roundtrip(tmp_path, toy_archive):
    entries, _ = toy_archive
    path = tmp_path / "m.csv"
    write_manifest(entries, path)
    assert read_manifest(path) == entries


def test_repository_manifest_is_consistent():
    entries = read_manifest(DEFAULT_MANIFEST)
    ids = [e.file_id for e in entries]
    assert len(ids) == len(set(ids)), "file_id tekil olmalı"
    by_id = {e.file_id: e for e in entries}
    for e in entries:
        assert e.dataset in {"nasa", "calce", "severson"}
        assert e.kind in {"download", "member"}
        if e.kind == "download":
            assert e.url.startswith("https://"), e.file_id
            assert e.accessed_utc, e.file_id
        else:
            assert e.parent in by_id, e.file_id
        if e.sha256:
            assert len(e.sha256) == 64 and int(e.sha256, 16) >= 0
        assert not e.relpath.startswith(("/", "..")), e.file_id
    # Beklenen hücre envanteri (docs/data_sources.md, Bölüm 5)
    cells = lambda ds: {c for e in entries if e.dataset == ds for c in e.cells.split(";") if c}  # noqa: E731
    assert len(cells("nasa")) == 34
    assert len(cells("calce")) == 15


def test_inventory_counts_expected_and_present(toy_archive):
    entries, root = toy_archive
    assert inventory(entries, root) == {"toy": {"expected_cells": 1, "present_cells": 0}}
    download(entries[0], root)
    extract(entries, root)
    assert inventory(entries, root) == {"toy": {"expected_cells": 1, "present_cells": 1}}
