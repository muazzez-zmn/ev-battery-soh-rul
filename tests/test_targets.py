import numpy as np
import pandas as pd
import pytest

from src.data.adapters.synthetic import SyntheticAdapter
from src.data.schema import TABLES, CellBundle, QualityFlag, conform
from src.targets import (
    LeakageError,
    TargetConfig,
    build_labels,
    check_feature_leakage,
    check_information_horizon,
    exclusion_summary,
    first_sustained_crossing,
    leakage_checklist,
    write_labels,
)


def _bundle(caps: dict[str, list[float]], nominal: float = 1.0, flags: dict | None = None) -> CellBundle:
    """Kapasite listelerinden şemaya uygun küçük bir paket üretir."""
    flags = flags or {}
    cells = pd.DataFrame(
        dict(dataset_id="synthetic", cell_id=list(caps), nominal_capacity_Ah=nominal,
             protocol="test", source_files="test")
    )
    rows = []
    for cid, cap in caps.items():
        for i, q in enumerate(cap, start=1):
            rows.append(dict(dataset_id="synthetic", cell_id=cid, cycle_index=i, source_cycle_id=str(i),
                             cycle_type="cycle", discharge_capacity_Ah=q,
                             quality_flag=int(flags.get((cid, i), 0))))
    return CellBundle(conform(cells, TABLES["cells"]), conform(pd.DataFrame(rows), TABLES["cycles"]))


def _cell(cell_labels, cid):
    return cell_labels.set_index("cell_id").loc[cid]


# ----------------------------------------------------------------- eşik geçişi


def test_simple_threshold_crossing_and_rul():
    caps = {"A": [1.00, 0.95, 0.90, 0.85, 0.81, 0.79, 0.77, 0.75]}
    cl, yl = build_labels(_bundle(caps))
    a = _cell(cl, "A")
    assert a.eol_observed and not a.censored and a.eol_cycle == 6  # ilk < %80 olan geçerli döngü
    assert list(yl["soh_pct"].round(1))[:3] == [100.0, 95.0, 90.0]
    np.testing.assert_array_equal(yl["rul_cycles"].to_numpy()[:5], [5, 4, 3, 2, 1])
    assert yl["rul_cycles"].iloc[5:].isna().all(), "RUL yalnız n < EOL için tanımlı"


def test_exactly_at_threshold_is_not_below():
    cl, _ = build_labels(_bundle({"A": [1.0, 0.9, 0.80, 0.80, 0.80, 0.79, 0.78, 0.77]}))
    assert _cell(cl, "A").eol_cycle == 6  # 80,0 eşik altı değildir


def test_capacity_recovery_does_not_trigger_eol():
    # Dinlenme sonrası toparlanma: 4. döngüde kısa süreli düşüş, sonra eşik üstü
    caps = {"A": [1.0, 0.9, 0.82, 0.79, 0.78, 0.83, 0.81, 0.79, 0.78, 0.76, 0.75]}
    cl, _ = build_labels(_bundle(caps), TargetConfig(persistence=3))
    assert _cell(cl, "A").eol_cycle == 8
    # Kalıcılık 1 olsaydı (yalnız ilk geçiş) erken ve yanlış EOL verirdi
    cl1, _ = build_labels(_bundle(caps), TargetConfig(persistence=1))
    assert _cell(cl1, "A").eol_cycle == 4


def test_crossing_at_end_of_test_is_flagged():
    # Test, eşiğin hemen altında durdurulmuş (NASA'daki %20 kayıpta durdurma gibi)
    cl, _ = build_labels(_bundle({"A": [1.0, 0.9, 0.85, 0.81, 0.79]}), TargetConfig(persistence=3))
    a = _cell(cl, "A")
    assert a.eol_observed and a.eol_at_end_of_test and a.eol_cycle == 5


def test_first_sustained_crossing_helper():
    assert first_sustained_crossing(np.array([90, 79, 81, 79, 78, 77.0]), 80, 3) == (3, False)
    assert first_sustained_crossing(np.array([90, 85, 82.0]), 80, 3) == (None, False)


# ----------------------------------------------------------------- sansür


def test_right_censored_cell_has_no_rul_and_last_record_is_not_eol():
    cl, yl = build_labels(_bundle({"A": [1.0, 0.95, 0.9, 0.86, 0.84]}))
    a = _cell(cl, "A")
    assert a.censored and not a.eol_observed and np.isnan(a.eol_cycle)
    assert a.exclusion_reason == "censored"
    assert yl["rul_cycles"].isna().all()
    np.testing.assert_array_equal(yl["rul_lower_bound"], [4, 3, 2, 1, 0])


def test_exclusion_summary_counts():
    b = _bundle({"A": [1.0, 0.85, 0.79, 0.78, 0.77], "B": [1.0, 0.95, 0.9], "C": [1.0, 0.7, 0.6, 0.5]})
    cl, _ = build_labels(b)
    s = exclusion_summary(cl).loc["synthetic"]
    assert (s.cells, s.eol_observed, s.censored) == (3, 2, 1)


# ----------------------------------------------------------------- referans ve geçersiz döngüler


def test_early_reference_uses_median_of_first_valid_cycles():
    caps = {"A": [0.90, 0.92, 0.91, 0.93, 0.89, 0.80, 0.70, 0.69, 0.68]}
    cfg = TargetConfig(q_ref_method="early_reference", early_reference_cycles=5, min_reference_cycles=3)
    cl, _ = build_labels(_bundle(caps), cfg)
    assert _cell(cl, "A").q_ref_Ah == pytest.approx(0.91)


def test_missing_reference_is_not_imputed():
    cfg = TargetConfig(q_ref_method="early_reference", min_reference_cycles=3)
    cl, yl = build_labels(_bundle({"A": [1.0, 0.9]}), cfg)
    a = _cell(cl, "A")
    assert a.exclusion_reason == "missing_reference" and np.isnan(a.q_ref_Ah)
    assert len(yl) == 0


def test_non_aging_and_missing_cycles_are_not_counted():
    caps = {"A": [1.0, 0.5, 0.95, np.nan, 0.90, 0.85, 0.79, 0.78, 0.77]}
    flags = {("A", 2): QualityFlag.NON_AGING}  # kalibrasyon döngüsü: düşük kapasite EOL sayılmamalı
    cl, yl = build_labels(_bundle(caps, flags=flags))
    a = _cell(cl, "A")
    assert a.n_valid_cycles == 7
    assert a.eol_cycle == 5  # geçerli döngü numarası (cycle_index 7)
    assert yl.loc[yl.label_cycle == 5, "cycle_index"].item() == 7
    assert 2 not in set(yl["cycle_index"]) and 4 not in set(yl["cycle_index"])


def test_severson_style_threshold_is_0p88_Ah():
    caps = {"A": [1.07, 1.0, 0.92, 0.881, 0.879, 0.87, 0.86]}
    cl, _ = build_labels(_bundle(caps, nominal=1.1))
    assert _cell(cl, "A").eol_cycle == 5  # 0,879 < 0,88 Ah


# ----------------------------------------------------------------- sızıntı


@pytest.mark.parametrize("col", ["discharge_capacity_Ah", "charge_capacity_Ah", "discharge_time_s",
                                 "discharge_capacity_Ah__lag1", "discharge_capacity_Ah__slope10"])
def test_soh_task_rejects_capacity_and_its_reconstructions(col):
    with pytest.raises(LeakageError):
        check_feature_leakage(["voltage_V__mean", col], "soh")


@pytest.mark.parametrize("task", ["soh", "rul", "early_life"])
def test_label_columns_are_forbidden_for_every_task(task):
    with pytest.raises(LeakageError):
        check_feature_leakage(["voltage_V__mean", "soh_pct__lag1"], task)


def test_capacity_history_is_allowed_for_rul_and_early_life():
    check_feature_leakage(["discharge_capacity_Ah__lag0", "discharge_capacity_Ah__slope10"], "rul")
    check_feature_leakage(["discharge_capacity_Ah__cycle2"], "early_life")


def test_information_horizon():
    cfg = TargetConfig(early_life_cycles=100)
    check_information_horizon(pd.Series([10, 50]), pd.Series([10, 60]), "rul", cfg)
    with pytest.raises(LeakageError, match="sonraki"):
        check_information_horizon(pd.Series([11]), pd.Series([10]), "rul", cfg)
    with pytest.raises(LeakageError):
        check_information_horizon(pd.Series([101]), pd.Series([0]), "early_life", cfg)


def test_leakage_checklist_and_separate_label_files(tmp_path):
    bundle = SyntheticAdapter(n_cells=3, max_cycles=200, seed=1).load()
    cl, yl = build_labels(bundle)
    features = bundle.cycles[["dataset_id", "cell_id", "cycle_index", "temperature_max_C"]].rename(
        columns={"temperature_max_C": "temperature_max_C__lag0"}
    )
    assert all(leakage_checklist(features, yl, "soh").values())
    bad = features.assign(soh_pct=1.0)
    assert not leakage_checklist(bad, yl, "soh")["etiket_sutunu_girdide_yok"]

    write_labels(cl, yl, tmp_path / "labels", TargetConfig())
    assert {p.name for p in (tmp_path / "labels").iterdir()} == {"cell_labels.csv", "cycle_labels.csv", "target_config.yaml"}


# ----------------------------------------------------------------- olanaksız ölçümler


def test_implausible_capacities_are_not_labelled():
    """Gerçek NASA'da %2–6 (yarıda kesilmiş deşarj) ve %120–130 (kayıt hatası) SOH değerleri vardı."""
    caps = {"A": [0.03, 0.95, 0.94, 0.30, 0.93, 0.92, 1.30, 0.91, 0.90, 0.89]}
    cl, yl = build_labels(_bundle(caps))
    assert _cell(cl, "A").n_implausible == 3
    assert list(yl.cycle_index) == [2, 3, 5, 6, 8, 9, 10]
    assert yl.soh_pct.between(85, 96).all()


def test_knee_and_small_recovery_are_kept():
    knee = [1.0 - 0.002 * k for k in range(30)] + [0.94 - 0.05 * k for k in range(1, 10)]
    recov = [1.0, 0.95, 0.90, 0.85, 0.80, 0.86, 0.79, 0.78, 0.77]
    cl, yl = build_labels(_bundle({"K": knee, "R": recov}))
    assert (cl.n_implausible == 0).all()
    assert len(yl[yl.cell_id == "K"]) == len(knee)
