"""Keşifsel analiz (#10) testleri: test kilidi, etiketsiz kapsam, karışıklık, dışlama kaydı, karar kaydı."""

from __future__ import annotations

import json
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import src.analysis.eda as eda
from src.analysis.eda import (
    EdaConfig,
    EdaError,
    QualityThresholds,
    adapter_exclusions,
    cell_quality,
    concat_bundles,
    confounding_table,
    coverage_table,
    development_view,
    label_exclusions,
    label_summary,
    quality_table,
    run_eda,
    sampling_intervals,
)
from src.data.adapters.synthetic import SyntheticAdapter
from src.data.schema import QualityFlag
from src.splits import DataAccessGuard, ProtocolError, cross_domain_split
from src.targets import TargetConfig


def fake(dataset: str, n: int, seed: int, chemistry=None, form=None, temp=30.0, protocol="cc_discharge_1C", ts=False):
    b = SyntheticAdapter(n_cells=n, max_cycles=120, seed=seed).load(include_timeseries=ts)
    for name in ("cells", "cycles", "timeseries", "resistance"):
        df = getattr(b, name)
        if df is not None:
            df["dataset_id"] = dataset
            df["cell_id"] = f"{dataset.upper()}_" + df["cell_id"]
    b.cells["chemistry"] = chemistry
    b.cells["form_factor"] = form
    b.cells["ambient_temperature_C"] = temp
    b.cells["protocol"] = protocol
    return b


@pytest.fixture()
def world():
    src = fake("nasa", 6, 1, "LCO", "cylindrical_18650", temp=24.0, protocol="cc_discharge_2A")
    tgt = fake("calce", 4, 2, "LCO", "prismatic", temp=25.0, protocol="cc_discharge_0p5C")
    bundle = concat_bundles([src, tgt])
    m = cross_domain_split({"nasa": src.cells.cell_id}, "calce", tgt.cells.cell_id, seed=0)
    return bundle, m


@pytest.fixture()
def cfg():
    return EdaConfig()


# --------------------------------------------------------------------------- test kilidi


def test_development_view_never_contains_target_cells(world):
    bundle, m = world
    view = development_view(bundle, m, 0, TargetConfig())
    assert set(view.bundle.cells.dataset_id) == {"nasa"} and set(view.bundle.cycles.dataset_id) == {"nasa"}
    assert set(view.cell_labels.dataset_id) == {"nasa"} and set(view.cycle_labels.dataset_id) == {"nasa"}
    assert set(view.access_log) <= {"train", "validation"}
    assert sorted(view.roles.role.unique()) == ["train", "validation"]


def test_run_eda_never_opens_test_role_nor_target_labels(world, cfg, tmp_path, monkeypatch):
    bundle, m = world

    def boom(self, df):
        raise AssertionError("EDA test rolünü açmaya çalıştı")

    seen = []
    real = eda.build_labels
    monkeypatch.setattr(DataAccessGuard, "test", boom)
    monkeypatch.setattr(eda, "build_labels", lambda b, c: seen.append(set(b.cycles.dataset_id)) or real(b, c))
    res = run_eda(bundle, [m], tmp_path, cfg, TargetConfig())
    assert res.scenarios == [m.name]
    assert seen == [{"nasa"}]  # etiket yalnız kaynak için üretildi
    rec = json.loads((tmp_path / m.name / "decisions.json").read_text(encoding="utf-8"))
    assert rec["test_accessed"] is False and set(rec["access_log"]) <= {"train", "validation"}
    assert rec["split_id"] == m.content_hash() and rec["eda_config_hash"] == cfg.source_hash
    summary = pd.read_csv(tmp_path / m.name / "summary.csv")
    assert set(summary.dataset_id) == {"nasa"}


def test_access_log_with_test_role_is_rejected(world, cfg):
    bundle, m = world
    view = development_view(bundle, m, 0, TargetConfig())
    view.access_log.append("test")
    with pytest.raises(ProtocolError):
        eda.decision_record(view, cfg, TargetConfig())


def test_scenario_skipped_when_source_not_loaded(world, cfg, tmp_path):
    bundle, m = world
    only_target = concat_bundles([fake("calce", 3, 5)])
    res = run_eda(only_target, [m], tmp_path, cfg, TargetConfig())
    assert res.scenarios == [] and "atlandı" in (tmp_path / "index.md").read_text(encoding="utf-8")


def test_families_filter(world, tmp_path):
    bundle, m = world
    res = run_eda(bundle, [m], tmp_path, EdaConfig(families=("author_reference",)), TargetConfig())
    assert res.scenarios == []


# --------------------------------------------------------------------------- etiketsiz kapsam


def test_coverage_ignores_capacity_columns(world):
    bundle, _ = world
    before = coverage_table(bundle)
    bundle.cycles["discharge_capacity_Ah"] = np.nan
    bundle.cycles["charge_capacity_Ah"] = 123.0
    pd.testing.assert_frame_equal(before, coverage_table(bundle))
    assert not any("capacity" in c for c in before.columns)


def test_coverage_reports_missing_sensor_and_resistance():
    a, b = fake("nasa", 2, 1), fake("calce", 2, 2)
    b.cycles["temperature_mean_C"] = np.nan
    b.resistance = None
    cov = coverage_table(concat_bundles([a, b])).set_index("dataset_id")
    assert cov.loc["calce", "avail_temperature_mean_C"] == 0 and cov.loc["nasa", "avail_temperature_mean_C"] == 1
    assert cov.loc["nasa", "resistance_methods"] == "dc_pulse" and cov.loc["calce", "resistance_methods"] == "yok"


def test_sampling_interval_and_gaps():
    rows = []
    for k, t in enumerate([0, 10, 20, 30, 40, 540, 550]):
        rows.append(dict(dataset_id="nasa", cell_id="A", cycle_index=1, sample_index=k, elapsed_time_s=float(t)))
    rows += [dict(dataset_id="nasa", cell_id="A", cycle_index=2, sample_index=0, elapsed_time_s=0.0)]
    s = sampling_intervals(pd.DataFrame(rows), gap_factor=10).iloc[0]
    assert s.sampling_median_s == 10 and s.large_gaps == 1  # döngüler arası geçiş aralık sayılmaz


def test_timeseries_coverage_from_real_shape():
    b = fake("nasa", 2, 3, ts=True)
    cov = coverage_table(b).iloc[0]
    assert cov.has_timeseries and cov.sampling_median_s > 0 and cov.avail_ts_voltage_V == 1


# --------------------------------------------------------------------------- karışıklık


def test_confounding_verdicts():
    a = fake("nasa", 3, 1, "LCO", "cylindrical_18650", temp=24.0, protocol="cc_discharge_2A").cells
    b = fake("severson", 3, 2, "LFP", "cylindrical_18650", temp=30.0,
             protocol="fastcharge:5C;discharge_4C_to_2.0V").cells
    b.loc[b.index[0], "protocol"] = "fastcharge:3C;discharge_4C_to_2.0V"
    a.loc[a.index[0], "ambient_temperature_C"] = 4.0
    t = confounding_table(pd.concat([a, b])).set_index("factor")
    assert "tamamen karışık" in t.loc["Katot kimyası", "verdict"]
    assert "aynı" in t.loc["Hücre biçimi", "verdict"]
    assert t.loc["Ortam sıcaklığı (°C)", "verdict"].startswith("yalnız nasa")
    assert t.loc["Şarj rejimi", "severson"] == "fastcharge:3C;fastcharge:5C"
    assert t.loc["Şarj rejimi", "nasa"] == "belirtilmemiş"
    assert "bilinmiyor" in t.loc["Üretici / model", "verdict"]


# --------------------------------------------------------------------------- kalite, eşikler, dışlamalar


def test_thresholds_warn_but_never_drop(world):
    bundle, m = world
    short = bundle.cycles[(bundle.cycles.cell_id == "NASA_SYN000") & (bundle.cycles.cycle_index > 10)].index
    bundle.cycles = bundle.cycles.drop(short).reset_index(drop=True)
    view = development_view(bundle, m, 0, TargetConfig())
    cq = cell_quality(view, QualityThresholds(min_valid_cycles=20)).set_index("cell_id")
    assert "geçerli döngü 10 < 20" in cq.loc["NASA_SYN000", "warnings"]
    assert cq.loc["NASA_SYN000", "action"] == "rapor edildi, dışlanmadı"
    assert label_summary(view).cells.sum() == 6  # hücre hâlâ analizde


def test_quality_table_counts_flags(world):
    bundle, _ = world
    bundle.cycles.loc[bundle.cycles.index[:3], "quality_flag"] = int(QualityFlag.CAPACITY_OUTLIER | QualityFlag.RESUMED)
    q = quality_table(bundle.cycles).set_index("dataset_id")
    first = bundle.cycles.dataset_id.iloc[0]
    assert q.loc[first, "flag_CAPACITY_OUTLIER"] == 3 and q.loc[first, "flag_RESUMED"] == 3
    assert q.loc[first, "cycles_flag_free"] == (bundle.cycles.dataset_id == first).sum() - 3


def test_label_exclusions_trace_flags(world):
    bundle, m = world
    i = bundle.cycles.index[(bundle.cycles.cell_id == "NASA_SYN001")][:2]
    bundle.cycles.loc[i, "quality_flag"] = int(QualityFlag.MISSING_MEASUREMENT)
    bundle.cycles.loc[i, "discharge_capacity_Ah"] = np.nan
    view = development_view(bundle, m, 0, TargetConfig())
    ex = label_exclusions(view)
    row = ex[ex.record.str.startswith("NASA_SYN001")].iloc[0]
    assert row.stage == "target" and row.reason == "MISSING_MEASUREMENT" and "2 döngü" in row.record


def test_adapter_exclusions_severson_and_generic():
    from src.data.adapters.severson import SeversonAdapter
    from tests.test_severson_adapter import make_raw

    ad = SeversonAdapter(raw=make_raw(), verify_checksums=False)
    ad.load()
    ex = adapter_exclusions(ad)
    assert len(ex) == 11 and (ex.level == "cell").all() and ex.reason.str.startswith("yazarlar:").all()

    q = SimpleNamespace(files_excluded=[{"file": "x_copy.xlsx", "reason": "kopya"}], overlapping_cycles_dropped=["f:3"],
                        impedance_dropped=[], impedance_invalid=[7], timeseries_excluded=[12], invalid_capacity=[4])
    g = adapter_exclusions(SimpleNamespace(dataset_id="calce", qc={"CS2_35": q}))
    assert sorted(g.level) == ["cycle", "cycle_value", "file", "measurement", "timeseries_cycle"]
    assert g.set_index("level").loc["file", "record"] == "CS2_35:x_copy.xlsx"


# --------------------------------------------------------------------------- yapılandırma ve karar kaydı


def test_committed_config_loads_and_is_report_only():
    c = EdaConfig.load()
    assert c.exclusion_policy == "report_only" and c.decisions and c.source_hash
    assert all(d["based_on"] in eda.ALLOWED_DECISION_BASES for d in c.decisions)
    assert all("#" in d["rationale"] or d["rationale"].endswith(".") for d in c.decisions)  # YAML yorum kesmesi yok


@pytest.mark.parametrize("bad, msg", [
    ({"decisions": [{"id": "X", "decision": "d", "rationale": "r", "based_on": "test"}]}, "kabul edilmez"),
    ({"decisions": [{"id": "X", "decision": "d", "rationale": "r", "based_on": "target_labels"}]}, "kabul edilmez"),
    ({"decisions": [{"id": "X", "decision": "d", "based_on": "metadata"}]}, "eksik alan"),
    ({"decisions": [{"id": "X", "decision": "d", "rationale": "r", "based_on": "metadata"}] * 2}, "yinelenen"),
    ({"exclusion_policy": "drop_bad_cells"}, "report_only"),
    ({"quality": {"min_cycles": 3}}, "bilinmeyen"),
])
def test_config_rejects_unsafe_decisions(tmp_path, bad, msg):
    import yaml

    p = tmp_path / "eda.yaml"
    p.write_text(yaml.safe_dump(bad, allow_unicode=True), encoding="utf-8")
    with pytest.raises(EdaError, match=msg):
        EdaConfig.load(p)


def test_decisions_markdown_lists_every_decision(world, tmp_path):
    bundle, m = world
    c = EdaConfig.load()
    run_eda(bundle, [m], tmp_path, c, TargetConfig())
    md = (tmp_path / m.name / "decisions.md").read_text(encoding="utf-8")
    for d in c.decisions:
        assert f"| {d['id']} |" in md
    assert "Test rolü açılmadı" in md


# --------------------------------------------------------------------------- uçtan uca


def test_smoke_cli_writes_reports(tmp_path):
    assert eda.main(["smoke", "--out", str(tmp_path)]) == 0
    (scen,) = [p for p in tmp_path.iterdir() if p.is_dir() and p.name != "coverage"]
    for f in ("summary.md", "quality.md", "cell_quality.md", "exclusions.md", "decisions.md", "protocols.md",
              "soh_curves.png", "eol_distribution.png", "cycle_counts.png", "initial_capacity.png", "protocols.png"):
        assert (scen / f).is_file(), f
    for f in ("coverage.md", "confounding.md", "adapter_exclusions.md", "coverage.png"):
        assert (tmp_path / "coverage" / f).is_file(), f
    assert "SENTETİK SMOKE" in (tmp_path / "index.md").read_text(encoding="utf-8")


def test_deterministic_tables(world, tmp_path):
    bundle, m = world
    run_eda(bundle, [m], tmp_path / "a", EdaConfig(), TargetConfig())
    run_eda(bundle, [m], tmp_path / "b", EdaConfig(), TargetConfig())
    for f in ("summary.csv", "quality.csv", "cell_quality.csv", "exclusions.csv", "protocols.csv"):
        assert (tmp_path / "a" / m.name / f).read_bytes() == (tmp_path / "b" / m.name / f).read_bytes()
