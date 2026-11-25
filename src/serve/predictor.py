"""Girdi sözleşmesi ve tahmin (#19). HTTP'den bağımsızdır; aynı fonksiyonlar çevrimdışı da kullanılır.

**Girdi sözleşmesi** (döngü başına bir satır, zaman sırasıyla):

| Sütun | Birim | Zorunlu | Not |
|---|---|---|---|
| ``cycle_index`` | — | evet | Tam sayı, kesin artan |
| ``charge_time_s`` | s | evet | Şarj süresi; 60–36 000 s |
| ``discharge_capacity_Ah`` | Ah | RUL için evet | Ölçülen tam deşarj kapasitesi |
| ``temperature_mean_C``, ``temperature_max_C`` | °C | hayır | Yalnız genişletilmiş modeller kullanır |

İstek düzeyinde: ``nominal_capacity_Ah`` (zorunlu, 0,1–500 Ah) ve ``chemistry`` (isteğe bağlı).
En çok ``MAX_ROWS`` satır kabul edilir.

**Tahmin üretilmeyen durumlar:**

- Zorunlu sütun yok, birim aralık dışında veya döngü sırası bozuk: hata döner.
- Geçmiş, paketin ``min_history_cycles`` değerinden kısa: tahmin yerine "yetersiz geçmiş" döner.
- RUL isteğinde kapasite geçmişi yok: RUL tahmini üretilmez.

**Uyarı verilen durumlar:**

- Kimya veya nominal kapasite eğitim alanında değil.
- Bir öznitelik eğitimdeki %1–99 aralığının dışında.

Uyarı tahmini engellemez ama ``suitability.ok = False`` yapar. Bu çalışma tahmin aralığı üretmez;
yanıtta uydurma bir güven yüzdesi yoktur.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.data.schema import CellBundle
from src.features.build import build_features

MAX_ROWS = 5000
REQUIRED = ("cycle_index", "charge_time_s")
OPTIONAL = ("discharge_capacity_Ah", "temperature_mean_C", "temperature_max_C")
RANGES = {"charge_time_s": (60, 36000), "discharge_capacity_Ah": (0.0, None), "temperature_mean_C": (-40, 90),
          "temperature_max_C": (-40, 120)}


class InputError(ValueError):
    """İstek sözleşmeye uymuyor; mesajlar kullanıcıya gösterilebilir."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def validate_input(rows: pd.DataFrame, nominal_capacity_Ah: float) -> pd.DataFrame:
    errors: list[str] = []
    if not isinstance(nominal_capacity_Ah, (int, float)) or not (0.1 <= float(nominal_capacity_Ah) <= 500):
        errors.append("nominal_capacity_Ah 0,1–500 Ah aralığında bir sayı olmalı")
    if len(rows) == 0:
        errors.append("en az bir döngü satırı gerekli")
    if len(rows) > MAX_ROWS:
        errors.append(f"en çok {MAX_ROWS} satır kabul edilir (gelen {len(rows)})")
    missing = [c for c in REQUIRED if c not in rows.columns]
    if missing:
        errors.append(f"zorunlu sütun eksik: {missing}")
    unknown = sorted(set(rows.columns) - set(REQUIRED) - set(OPTIONAL))
    if unknown:
        errors.append(f"tanınmayan sütun: {unknown}")
    if errors:
        raise InputError(errors)
    df = rows.copy()
    for c in df.columns:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    if df["cycle_index"].isna().any() or not (df["cycle_index"] % 1 == 0).all():
        errors.append("cycle_index tam sayı olmalı")
    elif not df["cycle_index"].is_monotonic_increasing or df["cycle_index"].duplicated().any():
        errors.append("cycle_index kesin artan olmalı (zaman sırası, tekrar yok)")
    for c, (lo, hi) in RANGES.items():
        if c not in df:
            continue
        if c == "discharge_capacity_Ah":
            hi = 1.5 * float(nominal_capacity_Ah)
        v = df[c].dropna()
        bad = (v < lo) | ((v > hi) if hi is not None else False)
        if bad.any():
            errors.append(f"{c}: {int(bad.sum())} değer {lo}–{hi} aralığı dışında (birim hatası?)")
    if df["charge_time_s"].isna().all():
        errors.append("charge_time_s tümüyle boş")
    if errors:
        raise InputError(errors)
    return df


def compute_features(df: pd.DataFrame, nominal_capacity_Ah: float, chemistry: str | None = None) -> pd.DataFrame:
    """Eğitimdeki öznitelik kodunun aynısıyla (``build_features``) özniteliği hesaplar."""
    d = df.copy()
    d["dataset_id"], d["cell_id"] = "request", "cell"
    d["cycle_index"] = d["cycle_index"].astype(int)
    for c in ("discharge_capacity_Ah", "temperature_mean_C", "temperature_max_C"):
        if c not in d:
            d[c] = np.nan
    cells = pd.DataFrame([{"dataset_id": "request", "cell_id": "cell", "nominal_capacity_Ah": float(nominal_capacity_Ah),
                           "chemistry": chemistry}])
    labels = d[["dataset_id", "cell_id", "cycle_index"]].assign(label_cycle=np.arange(1, len(d) + 1))
    return build_features(CellBundle(cells=cells, cycles=d, timeseries=None, resistance=None), labels)


def suitability(pkg: dict, feats_last: pd.Series, nominal_capacity_Ah: float, chemistry: str | None, n_history: int) -> dict:
    meta = pkg["meta"]
    dom = meta["training_domain"]
    warnings, ood = [], []
    if chemistry and dom["chemistry"] and chemistry.upper() not in [c.upper() for c in dom["chemistry"]]:
        warnings.append(f"kimya {chemistry!r} eğitim alanında değil ({dom['chemistry']})")
    if not chemistry:
        warnings.append("kimya belirtilmedi; alan uygunluğu tam denetlenemedi")
    noms = dom["nominal_capacity_Ah"]
    if noms and not (min(noms) * 0.5 <= nominal_capacity_Ah <= max(noms) * 2):
        warnings.append(f"nominal kapasite {nominal_capacity_Ah} Ah eğitim aralığından ({noms}) çok farklı")
    for c in meta["features"]:
        v, lo, hi = feats_last.get(c), dom["feature_p01"].get(c), dom["feature_p99"].get(c)
        if v is None or pd.isna(v) or lo is None or hi is None:
            continue
        if v < lo or v > hi:
            ood.append(c)
    if ood:
        warnings.append(f"{len(ood)} öznitelik eğitimdeki %1–99 aralığının dışında: {ood}")
    enough = n_history >= meta["min_history_cycles"]
    return {"ok": enough and not warnings, "enough_history": enough, "history_cycles": n_history,
            "min_history_cycles": meta["min_history_cycles"], "warnings": warnings, "out_of_domain_features": ood}


def predict(packages: dict[str, dict], rows: pd.DataFrame, nominal_capacity_Ah: float, chemistry: str | None = None,
            all_cycles: bool = False) -> dict[str, Any]:
    """Son döngü (veya tüm döngüler) için SOH ve/veya RUL. Yanıtta sürüm ve uygunluk bilgisi bulunur."""
    df = validate_input(rows, nominal_capacity_Ah)
    feats = compute_features(df, nominal_capacity_Ah, chemistry)
    out: dict[str, Any] = {"cycle_index": int(df["cycle_index"].iloc[-1]), "n_cycles": int(len(df)), "results": {}}
    for task, pkg in packages.items():
        meta = pkg["meta"]
        res: dict[str, Any] = {"model_version": meta["version"], "unit": meta["unit"],
                               "target_config": meta["target_config"]}
        X = feats[meta["features"]]
        last = feats.iloc[-1]
        res["suitability"] = suitability(pkg, last, float(nominal_capacity_Ah), chemistry, len(df))
        needs_cap = any(c.startswith("discharge_capacity_Ah") for c in meta["features"])
        if needs_cap and df.get("discharge_capacity_Ah", pd.Series(dtype=float)).notna().sum() < meta["min_history_cycles"]:
            res.update(value=None, reason="RUL için kapasite geçmişi (discharge_capacity_Ah) gerekli")
        elif not res["suitability"]["enough_history"]:
            res.update(value=None, reason=f"yetersiz geçmiş: en az {meta['min_history_cycles']} döngü gerekli")
        else:
            pred = pkg["model"].predict(X if all_cycles else X.iloc[[-1]])
            pred = np.maximum(pred, 0.0) if task == "rul" else pred
            res["value"] = float(pred[-1])
            if all_cycles:
                res["values"] = [float(v) for v in pred]
        key = "soh_pct" if task == "soh" else "rul_cycles"
        out["results"][key] = res
    return out
