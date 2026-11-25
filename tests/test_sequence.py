"""LSTM (#14) ve Transformer (#15): pencere, maske, bilgi ufku, çıktı boyutu, benchmark entegrasyonu."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.models.sequence import make_windows


def _cells(n_cells=6, n=60, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for c in range(n_cells):
        life = 40 + 10 * c
        for k in range(1, n + 1):
            rows.append(dict(dataset_id="nasa", cell_id=f"C{c}", cycle_index=k, label_cycle=k,
                             a=1 - 0.003 * k * (1 + 0.1 * c) + rng.normal(0, 0.001), b=float(k), y=100 - 0.3 * k * (1 + 0.1 * c)))
    return pd.DataFrame(rows)


def test_windows_are_causal_left_padded_and_masked():
    df = _cells(2, 5)
    df = df.sample(frac=1, random_state=1)  # sıra karışık olsa da hücre/döngü sırası kullanılmalı
    X, M, _ = make_windows(df, ["b"], window=3)
    for i, r in enumerate(df.itertuples()):
        k = r.label_cycle
        exp = [max(0, x) for x in range(k - 2, k + 1)]
        got = [X[i, j, 0] if M[i, j] else 0 for j in range(3)]
        assert got == [float(e) if e >= 1 else 0.0 for e in exp]  # son adım = k, önce geçmiş, yoksa dolgu
        assert M[i].sum() == min(k, 3) and M[i, -1]


def test_windows_do_not_mix_cells():
    df = _cells(2, 4)
    X, M, _ = make_windows(df, ["b"], window=6)
    first_c1 = df.index[(df.cell_id == "C1") & (df.label_cycle == 1)][0]
    assert M[first_c1].sum() == 1  # C1'in ilk satırı C0'ın geçmişini görmüyor


@pytest.mark.parametrize("kind", ["lstm", "transformer"])
def test_future_changes_do_not_affect_past_predictions_and_shapes(kind):
    pytest.importorskip("torch")
    from src.models.sequence import SequenceRegressor

    df = _cells()
    m = SequenceRegressor(kind=kind, feature_cols=["a", "b"], window=10, hidden=16, max_epochs=3, patience=2, seed=0)
    m.fit(df, df["y"])
    p1 = m.predict(df)
    assert p1.shape == (len(df),) and np.isfinite(p1).all()
    df2 = df.copy()
    late = df2.label_cycle > 30
    df2.loc[late, ["a", "b"]] = df2.loc[late, ["a", "b"]] * 5 + 7  # geleceği boz
    p2 = m.predict(df2)
    early = (df.label_cycle <= 30).to_numpy()
    np.testing.assert_allclose(p1[early], p2[early], rtol=1e-5, atol=1e-5)
    assert not np.allclose(p1[~early], p2[~early])
    info = m.info()
    assert info["n_params"] > 0 and info["best_epoch"] >= 1 and len(info["curve"]) == info["epochs_run"]


@pytest.mark.parametrize("kind", ["lstm", "transformer"])
def test_padding_values_are_ignored(kind):
    """Kısa geçmişte dolgu bölgesinin içeriği tahmini değiştirmemeli (maske)."""
    torch = pytest.importorskip("torch")
    from src.models.sequence import SequenceRegressor

    df = _cells(4, 20)
    m = SequenceRegressor(kind=kind, feature_cols=["a", "b"], window=8, hidden=8, max_epochs=1, seed=1).fit(df, df["y"])
    X, M = m._prep(df)
    Xt, Mt = torch.from_numpy(X), torch.from_numpy(M)
    short = np.where(M.sum(1) < 8)[0]
    X2 = Xt.clone()
    X2[~Mt] = 123.0
    m.net_.eval()
    with torch.no_grad():
        a = m.net_(Xt[short], Mt[short]).numpy()
        b = m.net_(X2[short], Mt[short]).numpy()
    np.testing.assert_allclose(a, b, rtol=1e-5, atol=1e-5)


def test_sequence_models_in_benchmark_three_seeds(tmp_path):
    pytest.importorskip("torch")
    import src.benchmark as bm
    from src.analysis.eda import concat_bundles
    from src.data.adapters.synthetic import SyntheticAdapter
    from src.features.build import write_feature_store
    from src.splits import cells_from_manifest
    from src.targets import TargetConfig

    ids = cells_from_manifest()
    parts = []
    for k, ds in enumerate(["nasa", "calce"]):
        b = SyntheticAdapter(n_cells=len(ids[ds]), max_cycles=120, seed=k).load()
        mp = dict(zip(sorted(b.cells.cell_id), ids[ds]))
        for name in ("cells", "cycles", "resistance"):
            getattr(b, name)["dataset_id"] = ds
            getattr(b, name)["cell_id"] = getattr(b, name)["cell_id"].map(mp)
        parts.append(b)
    write_feature_store(concat_bundles(parts), tmp_path / "s", TargetConfig())
    store = bm.Store.load(tmp_path / "s")
    metrics = bm.run_benchmark(store, tmp_path / "o", families=("cross_domain_zero_shot",), quick=True, tasks=("soh",),
                               models={"lstm"})
    ok = metrics[metrics.status == "ok"]
    assert set(ok.seed) == {2024, 2025, 2026} and (ok.n_params > 0).all()
    for _, g in ok.groupby("scenario"):  # seçim yalnız ilk tohumda; diğerleri aynı parametreyi kullanır
        assert g.sort_values("seed").selection_reused.tolist() == [False, True, True]
        assert g.selected_params.nunique() == 1
    assert (ok.access_log == "train,validation,freeze,train_final,test").all()
