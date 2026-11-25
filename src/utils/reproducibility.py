"""Seed sabitleme ve veri/split parmak izleri."""

from __future__ import annotations

import hashlib
import os
import random
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd


def set_global_seed(seed: int) -> None:
    """Python, NumPy ve (kuruluysa) PyTorch rastgelelik kaynaklarını sabitler."""
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed)
    try:
        import torch  # type: ignore

        torch.manual_seed(seed)
        torch.use_deterministic_algorithms(True, warn_only=True)
    except ImportError:
        pass


def hash_dataframe(df: pd.DataFrame) -> str:
    """Sütun adları, tipleri ve değerleri üzerinden kararlı SHA-256 özeti."""
    h = hashlib.sha256()
    h.update("|".join(f"{c}:{t}" for c, t in df.dtypes.astype(str).items()).encode())
    h.update(pd.util.hash_pandas_object(df, index=False).values.tobytes())
    return h.hexdigest()


def hash_files(paths: Iterable[str | Path], chunk_size: int = 1 << 20) -> str:
    """Dosyaların (sıralı yol + içerik) birleşik SHA-256 özeti. Ham veri manifesti için."""
    h = hashlib.sha256()
    for p in sorted(Path(x) for x in paths):
        h.update(p.as_posix().encode())
        with open(p, "rb") as f:
            for chunk in iter(lambda: f.read(chunk_size), b""):
                h.update(chunk)
    return h.hexdigest()


def split_id(assignment: dict[str, Iterable[str]]) -> str:
    """Bölüm adı → hücre kimlikleri eşlemesinden kısa, kararlı bir split kimliği üretir."""
    h = hashlib.sha256()
    for part in sorted(assignment):
        h.update(part.encode())
        h.update(",".join(sorted(map(str, assignment[part]))).encode())
    return h.hexdigest()[:16]
