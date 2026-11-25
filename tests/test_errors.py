"""Hata analizi (#18): hücre bootstrap'ı, eşleştirilmiş fark, gözlem/hipotez ayrımı, uçtan uca."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.analysis.errors import bootstrap_ci, cell_table, ci_table, comparison_table, findings, paired_diff_ci


def _pred(n_cells=8, rows=30, err_a=1.0, err_b=2.0, seed=0):
    rng = np.random.default_rng(seed)
    out = []
    for model, e in (("ridge", err_b), ("random_forest", err_a)):
        for c in range(n_cells):
            y = np.linspace(100, 80, rows)
            out.append(pd.DataFrame({"scenario": "s", "task": "soh", "model": model, "feature_set": "common", "fold": 0,
                                     "dataset_id": "nasa", "cell_id": f"C{c}", "label_cycle": np.arange(1, rows + 1),
                                     "y_true": y, "y_pred": y + e * (1 + 0.1 * c) * rng.choice([-1, 1], rows)}))
    return pd.concat(out, ignore_index=True)


def test_bootstrap_resamples_cells_not_cycles():
    mean, lo, hi = bootstrap_ci(np.array([1.0, 1.0, 1.0, 9.0]), n_boot=4000)
    assert mean == pytest.approx(3.0)
    assert lo < 3.0 < hi and lo >= 1.0 and hi <= 9.0
    m1, *_ = bootstrap_ci(np.array([2.0]))
    assert m1 == 2.0


def test_paired_difference_detects_consistent_gain():
    a = pd.Series([1.0, 1.1, 0.9, 1.2, 1.0], index=list("abcde"))
    b = a + 1.0
    r = paired_diff_ci(a, b, n_boot=2000)
    assert r["diff"] == pytest.approx(-1.0) and r["hi"] < 0 and r["p_a_better"] == 1.0
    assert paired_diff_ci(a, pd.Series(dtype=float))["n_cells"] == 0


def test_tables_and_findings_separate_observation_and_hypothesis():
    cells = cell_table(_pred())
    ci = ci_table(cells, n_boot=500)
    assert set(ci.model) == {"ridge", "random_forest"} and (ci.n_cells == 8).all()
    comp = comparison_table(cells, {"soh": ("ridge", "common")}, n_boot=500)
    rf = comp[comp.model == "random_forest"].iloc[0]
    assert rf["diff"] < 0 and rf["hi"] < 0  # RF hatası her hücrede yarı yarıya
    text = findings(ci, comp, pd.DataFrame(), pd.DataFrame())
    obs, hyp = text.split("## Hipotezler")
    assert "## Gözlemler" in obs and "makro MAE" in obs and "%95 GA" in obs
    assert "atfedilemez" in hyp and "makro MAE" not in hyp


def test_end_to_end_run(tmp_path):
    bench = tmp_path / "bench"
    (bench / "predictions").mkdir(parents=True)
    _pred().to_csv(bench / "predictions" / "p.csv.gz", index=False)
    feats = tmp_path / "f"
    feats.mkdir()
    pd.DataFrame({"dataset_id": "nasa", "cell_id": [f"C{c}" for c in range(8)], "protocol": "cc", "batch_id": "b"}).to_csv(
        feats / "cells.csv", index=False)
    from src.analysis.errors import run

    info = run(bench, feats, tmp_path / "out", n_boot=200, importance=False)
    assert info["n_predictions"] == 480
    for f in ("summary.md", "findings.md", "bootstrap_ci.csv", "paired_vs_reference.csv", "binned_errors.csv", "subgroups.csv"):
        assert (tmp_path / "out" / f).is_file(), f
    assert any(n.startswith("ci_soh") for n in info["figures"])
