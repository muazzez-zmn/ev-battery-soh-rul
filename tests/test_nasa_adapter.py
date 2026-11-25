"""NASA adaptörü testleri (#5).

Gerçek veri depoya eklenmediği için testler, NASA dosyalarıyla **aynı MATLAB yapısında** küçük
dosyalar üretir (``cycle`` yapı dizisi; ``type``/``ambient_temperature``/``time``/``data`` alanları).
Gerçek dosyalarla karşılaştırma ``python -m src.data.adapters.nasa report`` ile yapılır.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.io import savemat

from src.data.adapters.nasa import (
    NOMINAL_CAPACITY_AH,
    VERIFIED_CELLS,
    NasaAdapter,
    NasaFormatError,
    raw_vs_output,
    read_mat,
    write_report,
)
from src.data.schema import QualityFlag

T0 = datetime(2008, 4, 2, 13, 8, 17)


def _datevec(dt: datetime) -> np.ndarray:
    return np.array([[dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second + dt.microsecond / 1e6]], dtype=float)


def _row(x) -> np.ndarray:
    return np.atleast_2d(np.asarray(x, dtype=float))


def charge(start: datetime, n: int = 40, amb: float = 24.0) -> dict:
    t = np.linspace(0, 9000, n)
    i = np.where(t < 5000, 1.5, 1.5 * np.exp(-(t - 5000) / 1200))
    v = np.minimum(3.5 + 0.7 * t / 5000, 4.2)
    return {"type": "charge", "ambient_temperature": amb, "time": _datevec(start),
            "data": {"Voltage_measured": _row(v), "Current_measured": _row(i), "Temperature_measured": _row(24 + t / 9000),
                     "Current_charge": _row(i), "Voltage_charge": _row(v), "Time": _row(t)}}


def discharge(start: datetime, cap: float, cutoff: float = 2.7, n: int = 30, amb: float = 24.0) -> dict:
    dur = cap / 2.0 * 3600
    t = np.linspace(0, dur, n)
    v = 4.1 - (4.1 - cutoff) * (t / dur) ** 3
    return {"type": "discharge", "ambient_temperature": amb, "time": _datevec(start),
            "data": {"Voltage_measured": _row(v), "Current_measured": _row(np.full(n, -2.0)), "Temperature_measured": _row(25 + 10 * t / dur),
                     "Current_load": _row(np.full(n, 2.0)), "Voltage_load": _row(v - 0.3), "Time": _row(t), "Capacity": float(cap)}}


def impedance(start: datetime, re: float = 0.055, rct: float = 0.08, amb: float = 24.0) -> dict:
    return {"type": "impedance", "ambient_temperature": amb, "time": _datevec(start),
            "data": {"Sense_current": _row(np.ones(5)), "Battery_current": _row(np.ones(5)), "Re": re, "Rct": rct}}


def records(n: int = 20, cap0: float = 1.86, fade: float = 0.006, cutoff: float = 2.7) -> list[dict]:
    """İlk deşarjdan önce bir empedans, sonra her döngü şarj + deşarj, her 5 döngüde bir empedans."""
    out, t = [impedance(T0)], T0 + timedelta(hours=1)
    for k in range(n):
        out.append(charge(t))
        t += timedelta(hours=3)
        out.append(discharge(t, cap0 - fade * k, cutoff))
        t += timedelta(hours=2)
        if (k + 1) % 5 == 0:
            out.append(impedance(t))
            t += timedelta(minutes=30)
    return out


def write_mat(root: Path, cell: str, recs: list[dict]) -> Path:
    path = root / "nasa" / "cells" / f"{cell}.mat"
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.empty((1, len(recs)), dtype=[("type", "O"), ("ambient_temperature", "O"), ("time", "O"), ("data", "O")])
    for j, r in enumerate(recs):
        arr[0, j] = (r["type"], float(r["ambient_temperature"]), r["time"], r["data"])
    savemat(path, {cell: {"cycle": arr}})
    return path


@pytest.fixture
def root(tmp_path: Path) -> Path:
    write_mat(tmp_path, "B0005", records(20, cutoff=2.7))
    write_mat(tmp_path, "B0006", records(16, cap0=2.03, fade=0.01, cutoff=2.5))
    return tmp_path


def adapter(root: Path, cells=("B0005", "B0006"), **kw) -> NasaAdapter:
    return NasaAdapter(root, list(cells), verify_checksums=False, **kw)


# --------------------------------------------------------------------------- okuma ve eşleme


def test_reads_structure_and_separates_record_types(root):
    recs = read_mat(root / "nasa/cells/B0005.mat")
    types = [r.type for r in recs]
    assert types.count("charge") == 20 and types.count("discharge") == 20 and types.count("impedance") == 5
    assert recs[1].start == T0 + timedelta(hours=1)
    assert recs[2].data["Capacity"] == pytest.approx(1.86)


def test_cycle_index_counts_discharges_not_records(root):
    ad = adapter(root)
    b = ad.load()
    c = b.cycles[b.cycles.cell_id == "B0005"]
    assert list(c.cycle_index) == list(range(1, 21))
    # kayıt 1 empedans, kayıt 2 şarj, kayıt 3 deşarj → ilk döngü rec2+rec3; 5. döngüden sonra empedans araya girer
    assert c.source_cycle_id.iloc[0] == "rec2+rec3"
    assert c.source_cycle_id.iloc[5] == "rec13+rec14"
    assert (c.cycle_type == "cycle").all()
    assert c.discharge_capacity_Ah.iloc[0] == pytest.approx(1.86)
    assert c.discharge_current_A.iloc[0] == pytest.approx(-2.0)


def test_impedance_never_moves_to_an_earlier_cycle_or_the_future(root):
    ad = adapter(root)
    b = ad.load()
    r = b.resistance[b.resistance.cell_id == "B0005"]
    # empedans 5., 10., 15., 20. deşarjdan SONRA ölçüldü → o döngülere bağlanır
    assert sorted(r[r.method == "eis_re"].cycle_index) == [5, 10, 15, 20]
    assert set(r.method) == {"eis_re", "eis_rct"}
    assert ad.qc["B0005"].impedance_dropped == [1]  # ilk deşarjdan önceki ölçüm atıldı, raporlandı


def test_cells_metadata_keeps_cutoff_voltage(root):
    b = adapter(root).load()
    cells = b.cells.set_index("cell_id")
    assert "to_2.7V" in cells.loc["B0005", "protocol"] and "to_2.5V" in cells.loc["B0006", "protocol"]
    assert cells.loc["B0005", "nominal_capacity_Ah"] == NOMINAL_CAPACITY_AH
    assert pd.isna(cells.loc["B0005", "chemistry"])  # kaynak belirtmiyor → tahmin edilmez


def test_timeseries_valid_and_ordered(root):
    ad = adapter(root)
    b = ad.load(include_timeseries=True)
    ts = b.timeseries[(b.timeseries.cell_id == "B0005") & (b.timeseries.cycle_index == 1)]
    assert len(ts) == 40 + 30
    assert (np.diff(ts.elapsed_time_s) >= 0).all()
    # deşarj, şarjın başlangıcından 3 saat sonra başlar
    assert ts[ts.step_type == "discharge"].elapsed_time_s.min() == pytest.approx(3 * 3600)
    assert set(ts.step_type) <= {"charge", "discharge", "rest"}


def test_start_time_not_invented_without_timezone(root):
    b = adapter(root).load()
    assert b.cycles.start_time_utc.isna().all()
    assert b.cycles.test_time_s.iloc[0] == pytest.approx(3600)


# --------------------------------------------------------------------------- kalite kontrolleri


def test_invalid_capacity_becomes_null_and_flagged(tmp_path):
    recs = records(10)
    recs[2 * 3 + 2]["data"]["Capacity"] = float("nan")  # 4. deşarj
    write_mat(tmp_path, "B0005", recs)
    ad = adapter(tmp_path, ["B0005"])
    c = ad.load().cycles
    assert pd.isna(c.discharge_capacity_Ah.iloc[3])
    assert c.quality_flag.iloc[3] & QualityFlag.MISSING_MEASUREMENT
    assert ad.qc["B0005"].invalid_capacity == [4]


def test_capacity_recovery_reported_not_smoothed(tmp_path):
    recs = records(12)
    # 8. deşarjdan önce 3 günlük bekleme ve 0,05 Ah toparlanma
    idx = [j for j, r in enumerate(recs) if r["type"] == "discharge"][7]
    for r in recs[idx - 1:]:
        r["time"] = _datevec(datetime(*map(int, r["time"][0][:5])) + timedelta(seconds=float(r["time"][0][5]), days=3))
    recs[idx]["data"]["Capacity"] += 0.05
    write_mat(tmp_path, "B0005", recs)
    ad = adapter(tmp_path, ["B0005"])
    c = ad.load().cycles
    q = ad.qc["B0005"]
    assert [x["cycle_index"] for x in q.recoveries] == [8]
    assert q.recoveries[0]["pause_h"] > 24
    assert 8 in q.long_pauses and c.quality_flag.iloc[7] & QualityFlag.TIME_DISCONTINUITY
    # değer olduğu gibi kalır (monotonlaştırma yok)
    assert c.discharge_capacity_Ah.iloc[7] > c.discharge_capacity_Ah.iloc[6]


def test_capacity_outlier_flagged(tmp_path):
    recs = records(15)
    idx = [j for j, r in enumerate(recs) if r["type"] == "discharge"][6]
    recs[idx]["data"]["Capacity"] = 1.2
    write_mat(tmp_path, "B0005", recs)
    ad = adapter(tmp_path, ["B0005"])
    c = ad.load().cycles
    assert ad.qc["B0005"].capacity_outliers == [7]
    assert c.quality_flag.iloc[6] & QualityFlag.CAPACITY_OUTLIER
    assert c.discharge_capacity_Ah.iloc[6] == pytest.approx(1.2)


def test_backwards_time_inside_record_excludes_timeseries(tmp_path):
    recs = records(6)
    idx = [j for j, r in enumerate(recs) if r["type"] == "discharge"][2]
    t = recs[idx]["data"]["Time"].copy()
    t[0, 10] = t[0, 5]  # zaman geri gidiyor
    recs[idx]["data"]["Time"] = t
    write_mat(tmp_path, "B0005", recs)
    ad = adapter(tmp_path, ["B0005"])
    b = ad.load(include_timeseries=True)
    assert 3 in ad.qc["B0005"].timeseries_excluded
    assert not (b.timeseries.cycle_index == 3).any()
    assert b.cycles.quality_flag.iloc[2] & QualityFlag.TIME_DISCONTINUITY


def test_repeated_timestamps_and_nan_samples_counted(tmp_path):
    recs = records(4)
    idx = [j for j, r in enumerate(recs) if r["type"] == "discharge"][0]
    t = recs[idx]["data"]["Time"].copy()
    t[0, 4] = t[0, 3]
    v = recs[idx]["data"]["Voltage_measured"].copy()
    v[0, 7] = np.nan
    recs[idx]["data"]["Time"], recs[idx]["data"]["Voltage_measured"] = t, v
    write_mat(tmp_path, "B0005", recs)
    ad = adapter(tmp_path, ["B0005"])
    ad.load(include_timeseries=True)
    assert ad.qc["B0005"].repeated_timestamps == 1
    assert ad.qc["B0005"].samples_dropped == 1


def test_consecutive_charges_reported(tmp_path):
    recs = records(5)
    recs.insert(1, charge(T0 + timedelta(minutes=10)))  # yarıda kalmış şarj
    write_mat(tmp_path, "B0005", recs)
    ad = adapter(tmp_path, ["B0005"])
    c = ad.load().cycles
    assert ad.qc["B0005"].unpaired_charges == [2]
    assert len(c) == 5 and c.source_cycle_id.iloc[0] == "rec3+rec4"


def test_positive_discharge_current_source_is_flipped(tmp_path):
    recs = records(4)
    for r in recs:
        if r["type"] in ("charge", "discharge"):
            r["data"]["Current_measured"] = -r["data"]["Current_measured"]
    write_mat(tmp_path, "B0005", recs)
    ad = adapter(tmp_path, ["B0005"])
    b = ad.load(include_timeseries=True)
    assert ad.qc["B0005"].sign_flipped
    assert b.cycles.discharge_current_A.iloc[0] == pytest.approx(-2.0)


def test_invalid_impedance_dropped_and_reported(tmp_path):
    recs = records(10)
    idx = [j for j, r in enumerate(recs) if r["type"] == "impedance"][1]
    recs[idx]["data"]["Re"] = -0.3
    write_mat(tmp_path, "B0005", recs)
    ad = adapter(tmp_path, ["B0005"])
    r = ad.load().resistance
    assert ad.qc["B0005"].impedance_invalid == [idx + 1]
    assert sorted(r[r.method == "eis_re"].cycle_index) == [10]
    assert sorted(r[r.method == "eis_rct"].cycle_index) == [5, 10]


# --------------------------------------------------------------------------- hatalar ve tekrarlanabilirlik


def test_missing_file_error_is_actionable(tmp_path):
    with pytest.raises(FileNotFoundError, match="acquire"):
        adapter(tmp_path, ["B0005"]).load()


def test_corrupt_file_error(tmp_path):
    p = tmp_path / "nasa/cells/B0005.mat"
    p.parent.mkdir(parents=True)
    p.write_text("bu bir MAT dosyası değil")
    with pytest.raises(NasaFormatError, match="B0005.mat"):
        adapter(tmp_path, ["B0005"]).load()


def test_wrong_structure_error(tmp_path):
    p = tmp_path / "nasa/cells/B0005.mat"
    p.parent.mkdir(parents=True)
    savemat(p, {"B0005": {"foo": np.ones(3)}})
    with pytest.raises(NasaFormatError, match="'cycle' alanı yok"):
        adapter(tmp_path, ["B0005"]).load()


def test_no_discharge_records_error(tmp_path):
    write_mat(tmp_path, "B0005", [charge(T0), impedance(T0 + timedelta(hours=3))])
    with pytest.raises(NasaFormatError, match="deşarj kaydı yok"):
        adapter(tmp_path, ["B0005"]).load()


def test_checksum_mismatch_detected(root):
    with pytest.raises(NasaFormatError, match="SHA-256"):
        NasaAdapter(root, ["B0005"], verify_checksums=True).load()


def test_unverified_cells_need_explicit_opt_in(root):
    with pytest.raises(ValueError, match="doğrulanmış kapsam"):
        NasaAdapter(root, ["B0025"])
    write_mat(root, "B0025", records(6, cutoff=2.0))
    b = NasaAdapter(root, ["B0025"], allow_unverified=True, verify_checksums=False).load()
    assert b.cells.protocol.iloc[0].startswith("inferred:") and "Doğrulanmamış" in b.cells.notes.iloc[0]


def test_deterministic(root):
    a = adapter(root).load(include_timeseries=True)
    b = adapter(root).load(include_timeseries=True)
    for name in ("cells", "cycles", "timeseries", "resistance"):
        pd.testing.assert_frame_equal(getattr(a, name), getattr(b, name))


def test_verified_scope_is_readme_subset():
    assert set(VERIFIED_CELLS) == {"B0005", "B0006", "B0007", "B0018"}
    assert {c: i.cutoff_V for c, i in VERIFIED_CELLS.items()} == {"B0005": 2.7, "B0006": 2.5, "B0007": 2.2, "B0018": 2.5}


# --------------------------------------------------------------------------- rapor


def test_report_and_raw_comparison(root, tmp_path):
    ad = adapter(root)
    b = ad.load(include_timeseries=True)
    cmp = raw_vs_output(ad, "B0005", b)
    assert (cmp.raw_Capacity_Ah == cmp.out_discharge_capacity_Ah).all()
    assert (cmp.raw_discharge_samples + 40 == cmp.out_timeseries_rows).all()
    path = write_report(ad, b, tmp_path / "out", ["B0005", "B0006"])
    text = path.read_text(encoding="utf-8")
    assert "Ham kayıt – çıktı karşılaştırması: B0005" in text and "B0006" in text
    s = pd.read_csv(tmp_path / "out/nasa_summary.csv")
    assert list(s.cycles) == [20, 16] and (s.impedance_dropped == 1).all()


def test_all_cells_with_partial_loading_excludes_unreadable_cell(tmp_path):
    """Analiz akışı 34 hücrenin tümünü kullanır; okunamayan hücre gerekçesiyle dışlanır, diğerleri yüklenir."""
    write_mat(tmp_path, "B0005", records())
    write_mat(tmp_path, "B0025", records(cutoff=2.0))
    bad = tmp_path / "nasa" / "cells" / "B0026.mat"
    bad.write_bytes(b"MATLAB bozuk")
    ad = NasaAdapter(tmp_path, cells=["B0005", "B0025", "B0026"], allow_unverified=True, verify_checksums=False,
                     allow_partial=True)
    bundle = ad.load()
    assert set(bundle.cells.cell_id) == {"B0005", "B0025"} and "B0026" in ad.excluded_cells
    assert "Doğrulanmamış" in bundle.cells.set_index("cell_id").loc["B0025", "notes"]
    with pytest.raises(Exception):
        NasaAdapter(tmp_path, cells=["B0005", "B0026"], allow_unverified=True, verify_checksums=False).load()
