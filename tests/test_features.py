"""Öznitelik çıkarımı (#11): geçmişe bakma, sızıntı kuralları, katalog."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.data.adapters.synthetic import SyntheticAdapter
from src.features.build import (FEATURE_CATALOG, FEATURE_SETS, build_features, expanding_reference, feature_columns,
                                rolling_slope, write_feature_store)
from src.targets import LeakageError, TargetConfig, build_labels


@pytest.fixture(scope="module")
def bundle():
    return SyntheticAdapter(n_cells=4, max_cycles=150, seed=3).load()


def test_expanding_reference_and_slope_use_only_past():
    x = pd.Series([np.nan, 10, 12, 11, 13, 14, 100, 100])
    ref = expanding_reference(x, n_ref=3)
    assert np.isnan(ref[0]) and ref[1] == 10 and ref[2] == 11 and ref[3] == 11 and ref[7] == 11
    y, t = pd.Series([1.0, 3.0, 5.0, 7.0]), pd.Series([0.0, 1.0, 2.0, 3.0])
    s = rolling_slope(y, t, window=3)
    assert np.isnan(s[1]) and s[2] == pytest.approx(2.0) and s[3] == pytest.approx(2.0)


def test_features_do_not_change_when_future_cycles_change(bundle):
    _, lab = build_labels(bundle, TargetConfig())
    full = build_features(bundle, lab)
    k = 60
    cut = bundle.cycles.copy()
    late = cut.cycle_index > k
    cut.loc[late, ["charge_time_s", "discharge_capacity_Ah", "temperature_mean_C"]] *= 1.7  # geleceği boz
    from src.data.schema import CellBundle

    b2 = CellBundle(cells=bundle.cells, cycles=cut, timeseries=None, resistance=bundle.resistance)
    f2 = build_features(b2, lab)
    cols = list(FEATURE_CATALOG.name)
    past = full.cycle_index <= k
    pd.testing.assert_frame_equal(full.loc[past, cols].reset_index(drop=True), f2.loc[past, cols].reset_index(drop=True))
    assert not full.loc[~past, cols].equals(f2.loc[~past, cols])


def test_feature_sets_respect_task_leakage_rules():
    assert not any(c.startswith("discharge_capacity_Ah") for c in feature_columns("common", "soh"))
    assert not any(c.startswith("discharge_capacity_Ah") for c in feature_columns("extended", "soh"))
    with pytest.raises(ValueError):
        feature_columns("history", "soh")
    assert "discharge_capacity_Ah__slope50" in feature_columns("history", "rul")
    from src.targets import check_feature_leakage

    with pytest.raises(LeakageError):
        check_feature_leakage(FEATURE_SETS["history"], "soh")


def test_catalog_complete_and_documented(bundle, tmp_path):
    info = write_feature_store(bundle, tmp_path, TargetConfig())
    feats = pd.read_csv(tmp_path / "features.csv.gz")
    cat = pd.read_csv(tmp_path / "feature_catalog.csv")
    assert set(cat.name) == set(feats.columns) - {"dataset_id", "cell_id", "cycle_index", "label_cycle"}
    assert cat[["unit", "sensor", "available_at", "cost", "leakage_risk", "group"]].notna().all().all()
    assert not ({"soh_pct", "rul_cycles", "eol_cycle"} & set(feats.columns))  # etiketler ayrı tabloda
    assert info["cells"] == 4 and (tmp_path / "cycle_labels.csv.gz").is_file()


def test_relative_features_start_at_one(bundle):
    _, lab = build_labels(bundle, TargetConfig())
    f = build_features(bundle, lab)
    first = f.sort_values("label_cycle").groupby("cell_id").first()
    assert np.allclose(first["charge_time_s__rel"], 1.0)
    assert (first["age__cycles"] == 1).all()
