"""Regresyon metrikleri. Ortak değerlendirme fonksiyonları #12'de genişletilecektir."""

from __future__ import annotations

import numpy as np


def regression_metrics(y_true, y_pred) -> dict[str, float]:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    err = y_pred - y_true
    nonzero = y_true != 0
    return {
        "n": int(y_true.size),
        "rmse": float(np.sqrt(np.mean(err**2))),
        "mae": float(np.mean(np.abs(err))),
        "mape_pct": float(np.mean(np.abs(err[nonzero] / y_true[nonzero])) * 100),
        "bias": float(np.mean(err)),
    }
