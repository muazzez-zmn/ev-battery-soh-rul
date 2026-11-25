"""Rapor tabloları (#21): deney çıktılarından otomatik üretim ve kaynak izi."""

from __future__ import annotations

import pandas as pd

import src.benchmark as bm
from src.analysis.errors import run as run_errors
from src.results import build
from tests.test_benchmark import store  # noqa: F401  (fixture)


def test_results_tables_are_generated_from_outputs(store, tmp_path):  # noqa: F811
    feats = tmp_path / "f"
    feats.mkdir()
    for name in ("cells", "cell_labels"):
        getattr(store, name).to_csv(feats / f"{name}.csv", index=False)
    store.cycle_labels.to_csv(feats / "cycle_labels.csv.gz", index=False)
    bench = tmp_path / "b"
    bm.run_benchmark(store, bench, families=("in_domain", "cross_domain_zero_shot"), quick=True,
                     models={"train_mean", "ridge", "slope_extrapolation"})
    run_errors(bench, feats, tmp_path / "e", n_boot=100, importance=False)
    text = build(feats, bench, tmp_path / "e", tmp_path / "results.md")
    assert "Başlangıçta EOL altı" in text and "RUL etiketli hücre" in text
    for head in ("## 1. Veri", "## 2. SOH", "## 3. RUL", "## 4. Genelleme açığı"):
        assert head in text
    assert "içi: NASA" in text and "NASA → CALCE" in text
    assert text.count("_Kaynak:") >= 4  # her tablonun altında kaynak
    assert "**" in text  # senaryodaki en iyi işaretli
    summary = pd.read_csv(bench / "summary.csv")
    v = summary[(summary.task == "soh") & (summary.model == "ridge") & (summary.family == "cross_domain_zero_shot")].mae_macro
    assert f"{v.iloc[0]:.2f}" in text  # tablodaki sayı kayıtlı çıktıdan
