"""Deney kayıt altyapısı.

Her deney ``<output_root>/<experiment_id>/`` altında şu dosyaları üretir:

- ``config.yaml``       : çalıştırılan birleşik yapılandırma
- ``run_info.json``     : deney kimliği, Git commit, seed, veri hash'i, split kimliği,
                          model ayarları, süre, cihaz ve paket sürümleri
- ``metrics.json``      : değerlendirme metrikleri
- ``predictions.csv``   : satır bazında gerçek ve tahmin değerleri
"""

from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

TRACKED_PACKAGES = ("numpy", "pandas", "scikit-learn", "scipy", "pyyaml", "xgboost", "torch")


def git_info(cwd: str | Path | None = None) -> dict[str, Any]:
    """Geçerli Git commit'ini ve çalışma ağacının kirli olup olmadığını döndürür."""

    def _run(*args: str) -> str | None:
        try:
            out = subprocess.run(
                ["git", *args], cwd=cwd, capture_output=True, text=True, check=True, timeout=10
            )
            return out.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return None

    commit = _run("rev-parse", "HEAD")
    status = _run("status", "--porcelain")
    return {"commit": commit, "dirty": bool(status) if status is not None else None}


def device_info() -> dict[str, Any]:
    info: dict[str, Any] = {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor() or None,
        "cpu_count": os.cpu_count(),
        "python": sys.version.split()[0],
        "accelerator": "cpu",
    }
    try:  # torch kurulu değilse sessizce geç
        import torch  # type: ignore

        if torch.cuda.is_available():
            info["accelerator"] = f"cuda:{torch.cuda.get_device_name(0)}"
    except ImportError:
        pass
    return info


def package_versions() -> dict[str, str | None]:
    versions: dict[str, str | None] = {}
    for name in TRACKED_PACKAGES:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def new_experiment_id(name: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}_{name}_{uuid.uuid4().hex[:6]}"


class ExperimentRun:
    """Bir deneyin kayıtlarını tek bir klasörde toplayan bağlam yöneticisi.

    Örnek::

        with ExperimentRun(config, output_root="reports/runs") as run:
            run.log_data_hash(h)
            run.log_split_id(s)
            run.log_metrics({"rmse": 0.1})
            run.log_predictions(df)
    """

    def __init__(self, config: dict[str, Any], output_root: str | Path, name: str | None = None):
        self.config = config
        name = name or config.get("experiment", {}).get("name", "run")
        self.experiment_id = new_experiment_id(name)
        self.dir = Path(output_root) / self.experiment_id
        self.info: dict[str, Any] = {
            "experiment_id": self.experiment_id,
            "name": name,
            "seed": config.get("seed"),
            "git": git_info(),
            "device": device_info(),
            "packages": package_versions(),
            "model": config.get("model"),
            "data_hash": None,
            "split_id": None,
        }
        self._t0: float | None = None

    def __enter__(self) -> "ExperimentRun":
        self.dir.mkdir(parents=True, exist_ok=False)
        with open(self.dir / "config.yaml", "w", encoding="utf-8") as f:
            yaml.safe_dump(self.config, f, sort_keys=False, allow_unicode=True)
        self.info["started_at"] = datetime.now(timezone.utc).isoformat()
        self._t0 = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        assert self._t0 is not None
        self.info["duration_s"] = round(time.perf_counter() - self._t0, 4)
        self.info["finished_at"] = datetime.now(timezone.utc).isoformat()
        self.info["status"] = "failed" if exc_type else "completed"
        if exc_type:
            self.info["error"] = f"{exc_type.__name__}: {exc}"
        self._write_json("run_info.json", self.info)

    def log_data_hash(self, value: str) -> None:
        self.info["data_hash"] = value

    def log_split_id(self, value: str) -> None:
        self.info["split_id"] = value

    def log_metrics(self, metrics: dict[str, Any]) -> None:
        self._write_json("metrics.json", metrics)

    def log_predictions(self, predictions: pd.DataFrame) -> None:
        predictions.to_csv(self.dir / "predictions.csv", index=False)

    def _write_json(self, filename: str, payload: dict[str, Any]) -> None:
        with open(self.dir / filename, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False, default=str)
