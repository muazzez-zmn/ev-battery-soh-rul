"""Ortak değerlendirme fonksiyonları (#12).

- **Birimler:** SOH yüzde puan (pp), RUL döngüdür. Hata = tahmin − gerçek; pozitif yanlılık aşırı tahmindir.
- **Ana skor (makro):** Önce her hücre için MAE, RMSE ve yanlılık hesaplanır, sonra hücreler arasında
  ortalanır. Böylece uzun ömürlü hücreler sonucu baskılamaz. Satır bazlı mikro skor ayrıca verilir.
- **MAPE:** RUL sıfıra yaklaştıkça patladığı için ana metrik değildir. Yalnız ``|y| ≥ mape_floor`` olan
  satırlarda raporlanır.
- **Geçersiz tahmin:** NaN tahmin (ör. eğimi pozitif hücrede eğim ekstrapolasyonu) "geçersiz" sayılır.
  Metrikler geçerli satırlarda hesaplanır; ``coverage`` geçerli satır oranıdır.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def regression_metrics(y_true, y_pred) -> dict[str, float]:
    """Satır bazlı (mikro) metrikler; NaN tahminler dışarıda bırakılır."""
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    ok = ~np.isnan(y_pred) & ~np.isnan(y_true)
    err = y_pred[ok] - y_true[ok]
    nonzero = y_true[ok] != 0
    if not ok.any():
        return {"n": 0, "rmse": np.nan, "mae": np.nan, "mape_pct": np.nan, "bias": np.nan}
    return {
        "n": int(ok.sum()),
        "rmse": float(np.sqrt(np.mean(err**2))),
        "mae": float(np.mean(np.abs(err))),
        "mape_pct": float(np.mean(np.abs(err[nonzero] / y_true[ok][nonzero])) * 100) if nonzero.any() else np.nan,
        "bias": float(np.mean(err)),
    }


def per_cell_metrics(pred: pd.DataFrame) -> pd.DataFrame:
    """``pred``: dataset_id, cell_id, y_true, y_pred. Hücre başına n, kapsama, MAE, RMSE, yanlılık."""
    rows = []
    for (ds, cell), g in pred.groupby(["dataset_id", "cell_id"], sort=False):
        ok = g["y_pred"].notna() & g["y_true"].notna()
        e = (g.loc[ok, "y_pred"] - g.loc[ok, "y_true"]).to_numpy(float)
        rows.append(dict(dataset_id=ds, cell_id=cell, n=int(len(g)), n_valid=int(ok.sum()),
                         coverage=float(ok.mean()) if len(g) else np.nan,
                         mae=float(np.abs(e).mean()) if len(e) else np.nan,
                         rmse=float(np.sqrt((e**2).mean())) if len(e) else np.nan,
                         bias=float(e.mean()) if len(e) else np.nan))
    return pd.DataFrame(rows, columns=["dataset_id", "cell_id", "n", "n_valid", "coverage", "mae", "rmse", "bias"])


def summarize(pred: pd.DataFrame, mape_floor: float = 50.0) -> dict[str, float]:
    """Makro (hücre ortalaması) ana skorlar + mikro skorlar + kapsama."""
    cells = per_cell_metrics(pred)
    micro = regression_metrics(pred["y_true"], pred["y_pred"])
    big = pred["y_true"].abs() >= mape_floor
    mape = regression_metrics(pred.loc[big, "y_true"], pred.loc[big, "y_pred"])["mape_pct"] if big.any() else np.nan
    valid_cells = cells[cells.n_valid > 0]
    return {
        "n_cells": int(len(cells)),
        "n_rows": int(len(pred)),
        "coverage": float(pred["y_pred"].notna().mean()) if len(pred) else np.nan,
        "cells_without_prediction": int((cells.n_valid == 0).sum()),
        "mae_macro": float(valid_cells.mae.mean()) if len(valid_cells) else np.nan,
        "rmse_macro": float(valid_cells.rmse.mean()) if len(valid_cells) else np.nan,
        "bias_macro": float(valid_cells.bias.mean()) if len(valid_cells) else np.nan,
        "mae_micro": micro["mae"],
        "rmse_micro": micro["rmse"],
        "bias_micro": micro["bias"],
        f"mape_pct_ge{int(mape_floor)}": mape,
    }
