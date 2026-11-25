"""Benchmark akışı (#16): seçim–dondurma–tek test sırası, hedefte fit yok, çıktılar."""

from __future__ import annotations

import pandas as pd
import pytest

import src.benchmark as bm
from src.analysis.eda import concat_bundles
from src.data.adapters.synthetic import SyntheticAdapter
from src.features.build import write_feature_store
from src.splits import DataAccessGuard, ProtocolError, cells_from_manifest
from src.targets import TargetConfig


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    """Gerçek NASA/CALCE hücre kimlikleriyle sentetik veri: kayıtlı split dosyaları doğrudan kullanılır."""
    ids = cells_from_manifest()
    parts = []
    for k, ds in enumerate(["nasa", "calce"]):
        b = SyntheticAdapter(n_cells=len(ids[ds]), max_cycles=250, seed=k).load()
        mp = dict(zip(sorted(b.cells.cell_id), ids[ds]))
        for name in ("cells", "cycles", "resistance"):
            df = getattr(b, name)
            df["dataset_id"] = ds
            df["cell_id"] = df["cell_id"].map(mp)
        parts.append(b)
    d = tmp_path_factory.mktemp("store")
    write_feature_store(concat_bundles(parts), d, TargetConfig())
    return bm.Store.load(d)


def _cross(store):
    ms, src = bm.scenario_manifests(store, ("cross_domain_zero_shot",))
    m = next(m for m in ms if m.name == "cross_domain_zero_shot__nasa__to__calce")
    assert src[m.name].startswith("splits/v1")
    return m


def test_target_rows_never_used_for_fitting(store, monkeypatch):
    m = _cross(store)
    seen = []
    real = bm.fit_model
    monkeypatch.setattr(bm, "fit_model", lambda model, X, y, w=None: seen.append(len(X)) or real(model, X, y, w))
    df = bm.task_frame(store, "soh")
    pred, rec = bm.run_one(df, m, 0, "soh", "ridge", "common", 0, quick=True)
    n_src = (df.dataset_id == "nasa").sum()
    assert max(seen) <= n_src  # hiçbir fit hedef satırı içermiyor
    assert set(pred.dataset_id) == {"calce"} and rec["status"] == "ok"
    assert rec["access_log"].split(",") == ["train", "validation", "freeze", "train_final", "test"]


def test_test_cannot_open_before_freeze(store):
    m = _cross(store)
    g = DataAccessGuard(m, 0)
    with pytest.raises(ProtocolError):
        g.test(bm.task_frame(store, "soh"))


def test_rul_only_on_observed_eol_before_eol(store):
    df = bm.task_frame(store, "rul")
    assert (df.y >= 0).all()
    observed = set(store.cell_labels.loc[store.cell_labels.eol_observed, "cell_id"])
    assert set(df.cell_id) <= observed


def test_reference_model_kept_out_of_learned_gap(store, tmp_path):
    metrics = bm.run_benchmark(store, tmp_path, families=("cross_domain_zero_shot",), quick=True,
                               models={"train_mean", "ridge", "soh_persistence_ref", "slope_extrapolation", "random_forest"},
                               save_models=True)
    ok = metrics[metrics.status == "ok"]
    assert {"soh", "rul"} <= set(ok.task)
    assert (ok.loc[ok.model == "soh_persistence_ref", "model_kind"] == "reference").all()
    summary = (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert "SOH: makro MAE" in summary and "RUL: makro MAE" in summary
    assert list(tmp_path.glob("predictions/*.csv.gz")) and list(tmp_path.glob("models/*.joblib"))
    p = pd.read_csv(next(tmp_path.glob("predictions/*nasa__to__calce*soh__ridge*")))
    assert set(p.columns) >= {"dataset_id", "cell_id", "cycle_index", "y_true", "y_pred", "scenario", "model"}


def test_selection_uses_validation_not_test(store, monkeypatch):
    """Seçim skoru yalnız doğrulama hücrelerinden: test etiketleri bozulsa da seçilen parametre aynı."""
    m = _cross(store)
    df = bm.task_frame(store, "soh")
    _, a = bm.run_one(df, m, 0, "soh", "ridge", "common", 0)
    bad = df.copy()
    bad.loc[bad.dataset_id == "calce", "y"] = 0.0
    _, b = bm.run_one(bad, m, 0, "soh", "ridge", "common", 0)
    assert a["selected_params"] == b["selected_params"] and a["val_mae_macro"] == b["val_mae_macro"]


def test_thin_per_cell_keeps_endpoints_and_caps_rows():
    df = pd.DataFrame({"dataset_id": "x", "cell_id": ["a"] * 1000 + ["b"] * 50, "label_cycle": list(range(1000)) + list(range(50))})
    t = bm.thin_per_cell(df, 200)
    assert (t.cell_id == "a").sum() == 200 and (t.cell_id == "b").sum() == 50
    a = t[t.cell_id == "a"].label_cycle
    assert a.min() == 0 and a.max() == 999


def test_fixed_params_skip_search_and_are_recorded(store):
    m = _cross(store)
    df = bm.task_frame(store, "soh")
    _, rec = bm.run_one(df, m, 0, "soh", "ridge", "common", 0, fixed_params={"alpha": 10.0})
    assert rec["selection_reused"] and rec["search_budget"] == 1 and rec["selected_params"] == '{"alpha": 10.0}'
    assert rec["access_log"].split(",") == ["train", "validation", "freeze", "train_final", "test"]
