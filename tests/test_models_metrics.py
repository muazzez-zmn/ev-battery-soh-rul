"""Ortak metrikler (#12), referans modeller (#12), RF/XGBoost (#13)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.evaluation.metrics import per_cell_metrics, regression_metrics, summarize
from src.models.registry import (SPECS, MeanLifeMinusAge, SlopeExtrapolation, build_model, cell_weights, fit_model,
                                 load_model, save_model)


def test_metrics_hand_computed_macro_vs_micro():
    # A hücresi: 3 satır, hatalar +1, +1, +1; B hücresi: 1 satır, hata −3; C: tahmin yok
    pred = pd.DataFrame({"dataset_id": "x", "cell_id": ["A", "A", "A", "B", "C"],
                         "y_true": [10, 20, 30, 40, 50.0], "y_pred": [11, 21, 31, 37, np.nan]})
    pc = per_cell_metrics(pred).set_index("cell_id")
    assert pc.loc["A", "mae"] == 1 and pc.loc["B", "mae"] == 3 and pc.loc["C", "n_valid"] == 0
    s = summarize(pred, mape_floor=25)
    assert s["mae_macro"] == pytest.approx(2.0)  # (1 + 3) / 2
    assert s["mae_micro"] == pytest.approx(6 / 4)  # (1+1+1+3)/4
    assert s["bias_macro"] == pytest.approx((1 - 3) / 2)
    assert s["rmse_micro"] == pytest.approx(np.sqrt((1 + 1 + 1 + 9) / 4))
    assert s["coverage"] == pytest.approx(0.8) and s["cells_without_prediction"] == 1
    assert s["mape_pct_ge25"] == pytest.approx(np.mean([1 / 30, 3 / 40]) * 100)  # |y| ≥ 25 satırlar


def test_regression_metrics_backwards_compatible_keys():
    m = regression_metrics([1, 2], [1, 4])
    assert set(m) == {"n", "rmse", "mae", "mape_pct", "bias"} and m["mae"] == 1


def test_mean_life_minus_age_uses_cell_weights():
    # Hücre 1: ömür 100 (4 satır), hücre 2: ömür 300 (1 satır) → hücre ağırlığıyla ortalama 200
    X = pd.DataFrame({"dataset_id": "x", "cell_id": ["a"] * 4 + ["b"], "age__cycles": [10, 20, 30, 40, 100.0]})
    y = np.array([90, 80, 70, 60, 200.0])
    m = MeanLifeMinusAge().fit(X, y, sample_weight=cell_weights(X))
    assert m.mean_life_ == pytest.approx(200)
    assert list(m.predict(pd.DataFrame({"age__cycles": [50.0, 500.0]}))) == [150, 0]


def test_slope_extrapolation_and_no_prediction_rule():
    X = pd.DataFrame({"discharge_capacity_Ah__soh_mean10": [90.0, 90.0, 90.0],
                      "discharge_capacity_Ah__slope50": [-5.0, 1.0, np.nan],  # %/100 döngü
                      "discharge_capacity_Ah__slope20": [np.nan, np.nan, -10.0]})
    p = SlopeExtrapolation(threshold_pct=80).predict(X)
    assert p[0] == pytest.approx(200) and np.isnan(p[1]) and p[2] == pytest.approx(100)


def test_specs_cover_tasks_and_grids_recorded():
    for name, spec in SPECS.items():
        assert spec.tasks and len(spec.grid) >= 1
    assert len(SPECS["random_forest"].grid) == 8 and len(SPECS["xgboost"].grid) == 8


def _toy(n=60, seed=0):
    rng = np.random.default_rng(seed)
    X = pd.DataFrame({"age__cycles": np.arange(n, dtype=float), "charge_time_s__rel": 1 - 0.002 * np.arange(n) + rng.normal(0, 0.001, n)})
    X.loc[5, "charge_time_s__rel"] = np.nan
    y = 100 - 0.2 * X["age__cycles"].to_numpy()
    return X, y


def test_random_forest_save_load_roundtrip(tmp_path):
    X, y = _toy()
    m = build_model("random_forest", SPECS["random_forest"].grid[0], seed=1)
    fit_model(m, X, y, np.ones(len(y)))
    path = save_model(tmp_path / "m.joblib", m, list(X.columns), {"seed": 1})
    again = load_model(path)
    assert again["features"] == list(X.columns) and again["meta"]["seed"] == 1
    np.testing.assert_allclose(again["model"].predict(X), m.predict(X))


def test_xgboost_save_load_roundtrip(tmp_path):
    pytest.importorskip("xgboost")
    X, y = _toy()
    m = build_model("xgboost", SPECS["xgboost"].grid[0], seed=1)
    fit_model(m, X, y, np.ones(len(y)))
    again = load_model(save_model(tmp_path / "x.joblib", m, list(X.columns), {}))
    np.testing.assert_allclose(again["model"].predict(X), m.predict(X))


def test_cell_weights_equalize_cells():
    df = pd.DataFrame({"dataset_id": "x", "cell_id": ["a"] * 9 + ["b"]})
    w = cell_weights(df)
    assert w[:9].sum() == pytest.approx(w[9]) and w.mean() == pytest.approx(1.0)
