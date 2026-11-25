import json
from collections import Counter

import numpy as np
import pandas as pd
import pytest

from src.data.adapters.synthetic import SyntheticAdapter
from src.models.registry import build_model
from src.splits import (
    LOCO_MAX_CELLS,
    SPLITS_DIR,
    DataAccessGuard,
    Fold,
    ProtocolError,
    SplitManifest,
    add_cell_key,
    build_manifests,
    cells_from_manifest,
    cross_domain_split,
    in_domain_split,
    load_groups,
    load_manifest,
    load_scenarios,
    main,
)


@pytest.fixture(scope="module")
def built():
    return build_manifests(cells_from_manifest(), load_scenarios(), load_groups())


# ----------------------------------------------------------------- sabit split dosyaları


def test_committed_split_files_are_up_to_date():
    assert main(["check"]) == 0, "python -m src.splits make çalıştırın"


def test_index_lists_ready_and_pending(built):
    manifests, pending = built
    idx = pd.read_csv(SPLITS_DIR / "index.csv")
    assert set(idx.loc[idx.status == "ready", "name"]) == {m.name for m in manifests}
    assert all(s.startswith("pending") for s in idx.loc[idx.status != "ready", "status"])
    # Severson hücre kimlikleri #7'den önce bilinmediği için ilgili senaryolar bekliyor
    assert all("severson" in p["missing"] for p in pending)


def test_splits_are_deterministic_and_seed_sensitive():
    cells = [f"C{i:02d}" for i in range(20)]
    a = in_domain_split("calce", cells, seed=1)
    b = in_domain_split("calce", cells, seed=1)
    c = in_domain_split("calce", cells, seed=2)
    assert a.content_hash() == b.content_hash() != c.content_hash()


# ----------------------------------------------------------------- hücre kesişimleri


def test_no_cell_overlap_in_any_committed_split(built):
    manifests, _ = built
    for m in manifests:
        loaded = load_manifest(m.name)  # validate() içerir
        for f in loaded.folds:
            assert not set(f.train) & set(f.validation)
            assert not set(f.train) & set(f.test)
            assert not set(f.validation) & set(f.test)


def test_in_domain_every_cell_tested_exactly_once(built):
    manifests, _ = built
    for m in (m for m in manifests if m.family == "in_domain"):
        tested = Counter(k for f in m.folds for k in f.test)
        assert set(tested.values()) == {1}
        assert set(tested) == set(m.folds[0].train + m.folds[0].validation + m.folds[0].test)


def test_cross_domain_test_is_whole_target_and_sources_exclude_target(built):
    manifests, _ = built
    cells = cells_from_manifest()
    for m in (m for m in manifests if m.family != "in_domain"):
        f = m.folds[0]
        assert {k.split("/")[0] for k in f.test} == {m.target}
        assert len(f.test) == len(cells[m.target])
        assert m.target not in {k.split("/")[0] for k in f.train + f.validation}


def test_validate_rejects_overlap_and_target_leak():
    bad = SplitManifest("x", "in_domain", ["nasa"], "nasa", "manual", 0,
                        [Fold(0, ["nasa/A", "nasa/B"], ["nasa/B"], ["nasa/C"])])
    with pytest.raises(ProtocolError, match="train∩validation"):
        bad.validate()
    leak = SplitManifest("y", "cross_domain_zero_shot", ["nasa"], "calce", "manual", 0,
                         [Fold(0, ["nasa/A", "calce/X"], [], ["calce/Y"])])
    with pytest.raises(ProtocolError, match="kaynak dışı"):
        leak.validate()


# ----------------------------------------------------------------- strateji


def test_small_dataset_uses_leave_one_cell_out():
    cells = [f"C{i}" for i in range(LOCO_MAX_CELLS)]
    m = in_domain_split("nasa", cells, seed=0)
    assert m.strategy == "leave_one_cell_out" and len(m.folds) == LOCO_MAX_CELLS
    assert all(len(f.test) == 1 and len(f.validation) >= 1 for f in m.folds)


def test_stratified_folds_spread_each_protocol_group():
    groups = load_groups()["nasa"]
    m = load_manifest("in_domain__nasa")
    assert m.strategy.startswith("stratified_group_kfold")
    group_of = {f"nasa/{c}": g for g, cs in groups.items() for c in cs}
    for g, cs in groups.items():
        per_fold = [sum(group_of[k] == g for k in f.test) for f in m.folds]
        # Grup büyüklüğü katlama sayısından küçük/eşitse hiçbir katlamada 1'den fazla olmamalı
        assert max(per_fold) - min(per_fold) <= 1, (g, per_fold)


def test_cross_domain_validation_has_cells_from_each_source():
    m = cross_domain_split({"nasa": [f"N{i}" for i in range(10)], "calce": [f"C{i}" for i in range(10)]},
                           "severson", ["S1", "S2"], seed=0, family="cross_domain_zero_shot")
    m.validate()
    assert {k.split("/")[0] for k in m.folds[0].validation} == {"calce", "nasa"}


# ----------------------------------------------------------------- erişim koruyucusu


@pytest.fixture
def toy():
    b = SyntheticAdapter(n_cells=6, max_cycles=60, seed=0).load()
    df = add_cell_key(b.cycles)
    m = in_domain_split("synthetic", sorted(b.cells["cell_id"]), seed=0)  # 6 hücre → LOCO
    return m, df


def test_test_data_is_locked_until_selection_is_frozen(toy):
    m, df = toy
    g = DataAccessGuard(m)
    g.train(df)
    g.validation(df)
    with pytest.raises(ProtocolError, match="freeze"):
        g.test(df)
    with pytest.raises(ProtocolError):
        g.train_final(df)
    h = g.freeze({"model": "ridge", "alpha": 1.0})
    assert len(h) == 16
    assert set(g.test(df)["cell_key"]) == set(m.folds[0].test)
    with pytest.raises(ProtocolError, match="yeniden seçim"):
        g.validation(df)
    with pytest.raises(ProtocolError, match="zaten dondurulmuş"):
        g.freeze({"model": "mean"})
    assert g.log == ["train", "validation", "freeze", "test"]


def test_guard_returns_only_role_cells(toy):
    m, df = toy
    g = DataAccessGuard(m)
    assert set(g.train(df)["cell_key"]) == set(m.folds[0].train)
    g.freeze({})
    assert set(g.train_final(df)["cell_key"]) == set(m.folds[0].train + m.folds[0].validation)


def test_preprocessing_is_fit_on_training_cells_only(toy):
    m, df = toy
    feats = ["temperature_max_C", "temperature_mean_C"]
    df = df.copy()
    # Test hücresine aşırı kaydırılmış değerler: ölçekleyici bunları görürse ortalama değişir
    df.loc[df.cell_key.isin(m.folds[0].test), feats] += 1000.0
    df.loc[df.index[:5], "temperature_mean_C"] = np.nan  # eksik değer → imputer + gösterge
    g = DataAccessGuard(m)
    train = g.train(df)
    model = build_model("ridge", {"alpha": 1.0}, seed=0).fit(train[feats], train["discharge_capacity_Ah"])
    imputer, scaler = model.steps[0][1], model.steps[1][1]
    np.testing.assert_allclose(imputer.statistics_, train[feats].median().to_numpy())
    np.testing.assert_allclose(scaler.mean_[:2], train[feats].fillna(train[feats].median()).mean().to_numpy())
    assert scaler.mean_[0] < 100  # test hücresinin +1000 kaydırması eğitim istatistiğine sızmadı
    g.freeze({"model": "ridge"})
    pred = model.predict(g.test(df)[feats])
    assert np.isfinite(pred).all()


def test_split_json_roundtrip(tmp_path):
    m = in_domain_split("nasa", [f"B{i}" for i in range(5)], seed=3)
    p = tmp_path / "m.json"
    p.write_text(json.dumps(m.to_dict()), encoding="utf-8")
    back = SplitManifest.from_dict(json.loads(p.read_text(encoding="utf-8")))
    assert back.content_hash() == m.content_hash()
