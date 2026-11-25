"""Doğrulanabilir model paketi (#19).

Paket, eğitimdeki ön işlemeyi **aynen** taşır. Servis eğitimde kullanılan pipeline'ı yükler, yeniden fit etmez.
Pakette şunlar bulunur:

- model (imputer ve ölçekleyici dahil pipeline) ve öznitelik sırası
- hedef tanımı (Q_ref yöntemi, EOL eşiği, kalıcılık)
- eğitim alanı: veri setleri, kimya, nominal kapasite ve özniteliklerin %1–99 aralığı
- iç doğrulama skoru, sürüm (içerik özeti) ve oluşturma zamanı

Paket yalnız sunucu tarafında üretilir ve yüklenir; kullanıcıdan model dosyası kabul edilmez.

Kullanım::

    python -m src.serve.package --features reports/real/features --out models/package
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from src.benchmark import Store, task_frame, thin_per_cell
from src.evaluation.metrics import summarize
from src.features.build import feature_columns
from src.models.registry import SPECS, build_model, cell_weights, fit_model

DEFAULT_CHOICES = {"soh": ("random_forest", "common"), "rul": ("random_forest", "history")}
MIN_HISTORY = {"soh": 5, "rul": 20}  # tahmin için gereken en az geçerli döngü
PACKAGE_FORMAT = 1


def _split_cells(df: pd.DataFrame, frac: float, seed: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    keys = (df["dataset_id"] + "/" + df["cell_id"]).unique()
    rng = np.random.default_rng(seed)
    val = set(rng.choice(sorted(keys), max(1, int(round(frac * len(keys)))), replace=False))
    is_val = (df["dataset_id"] + "/" + df["cell_id"]).isin(val)
    return df[~is_val], df[is_val]


def build_package(store: Store, task: str, model: str, fset: str, out_dir: str | Path, seed: int = 2024,
                  target_config: dict | None = None) -> Path:
    """Parametreyi hücre bazlı iç doğrulamayla seçer, tüm hücrelerle yeniden eğitir ve paketi yazar."""
    spec = SPECS[model]
    if spec.kind not in ("learned", "baseline"):
        raise ValueError(f"{model}: pakete yalnız scikit-learn uyumlu modeller girer")
    cols = feature_columns(fset, task)
    df = task_frame(store, task)
    tr, va = _split_cells(df, 0.2, seed)
    scores = []
    for params in spec.grid:
        m = build_model(model, params, seed)
        t = thin_per_cell(tr)
        fit_model(m, t[cols], t["y"].to_numpy(float), cell_weights(t) if spec.cell_weights else None)
        scores.append(summarize(va.assign(y_true=va["y"], y_pred=m.predict(va[cols])))["mae_macro"])
    best = int(np.nanargmin(scores))
    params = spec.grid[best]
    final = thin_per_cell(df)
    m = build_model(model, params, seed)
    fit_model(m, final[cols], final["y"].to_numpy(float), cell_weights(final) if spec.cell_weights else None)

    cells = store.cells
    used = cells.merge(df[["dataset_id", "cell_id"]].drop_duplicates(), on=["dataset_id", "cell_id"])
    q = df[cols].quantile([0.01, 0.99])
    meta: dict[str, Any] = {
        "format": PACKAGE_FORMAT,
        "task": task, "model": model, "feature_set": fset, "features": cols, "params": params, "seed": seed,
        "unit": "SOH yüzde (nominal kapasiteye göre)" if task == "soh" else "RUL döngü (EOL eşiğine kalan)",
        "target_config": target_config or {"q_ref_method": "nominal", "eol_threshold_pct": 80.0, "persistence": 3},
        "min_history_cycles": MIN_HISTORY[task],
        "training_domain": {
            "datasets": sorted(used.dataset_id.unique()),
            "n_cells": int(len(used)),
            "chemistry": sorted(used.chemistry.dropna().unique().tolist()),
            "nominal_capacity_Ah": sorted(used.nominal_capacity_Ah.dropna().unique().tolist()),
            "feature_p01": {c: (None if pd.isna(q.loc[0.01, c]) else float(q.loc[0.01, c])) for c in cols},
            "feature_p99": {c: (None if pd.isna(q.loc[0.99, c]) else float(q.loc[0.99, c])) for c in cols},
        },
        "internal_validation": {"mae_macro": float(scores[best]), "search_budget": len(spec.grid),
                                "note": "hücre bazlı %20 iç doğrulama; dış genelleme skoru için reports/benchmark"},
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "commit": os.environ.get("GITHUB_SHA"),
    }
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{task}.joblib"
    joblib.dump({"model": m, "meta": meta}, path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:12]
    meta["version"] = f"{task}-{model}-{fset}-{digest}"
    joblib.dump({"model": m, "meta": meta}, path)
    (out / f"{task}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def load_package(path: str | Path) -> dict[str, Any]:
    """Yalnız sunucunun kendi dizinindeki, bu kod tarafından üretilmiş paketleri yükler."""
    pkg = joblib.load(path)
    if not isinstance(pkg, dict) or pkg.get("meta", {}).get("format") != PACKAGE_FORMAT:
        raise ValueError(f"{path}: tanınmayan paket biçimi")
    return pkg


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m src.serve.package")
    p.add_argument("--features", required=True)
    p.add_argument("--out", default="models/package")
    p.add_argument("--tasks", nargs="+", default=["soh", "rul"])
    a = p.parse_args(argv)
    store = Store.load(a.features)
    for task in a.tasks:
        model, fset = DEFAULT_CHOICES[task]
        path = build_package(store, task, model, fset, a.out)
        print(f"{task}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
