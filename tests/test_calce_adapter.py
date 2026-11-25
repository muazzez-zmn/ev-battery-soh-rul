"""CALCE CS2 adaptörü testleri (#6).

Gerçek arşivler depoda olmadığı için testler Arbin çıktısı biçiminde küçük dosyalar üretir:
``Channel_…`` sayfası, ``Cycle_Index`` her dosyada 1'den başlar, kapasite sayaçları dosya boyunca
birikir. ``.txt`` için döngü sütunu ve birimi farklı bir biçim de denenir.
"""

from __future__ import annotations

import io
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from src.data.adapters.calce import (
    GROUPS,
    CalceAdapter,
    CalceFormatError,
    file_date,
    load_cell_groups,
    map_columns,
    segment_cycles,
    write_report,
)
from src.data.schema import QualityFlag

ROOT = Path(__file__).resolve().parents[1]


def arbin_cycles(start: datetime, caps: list[float], i_dis: float = 1.1, partial: bool = False, ir: float | None = 0.08,
                 n: int = 12, test_time0: float = 0.0) -> pd.DataFrame:
    """Her döngü: 0,55 A CC şarj → 4,2 V, dinlenme, deşarj → 2,7 V, dinlenme. Kapasite sayaçları birikir."""
    rows, t, qc, qd = [], test_time0, 0.0, 0.0
    for c, cap in enumerate(caps, start=1):
        v_lo, v_hi = (3.77, 4.2) if partial else (2.7, 4.2)
        tc = cap / 0.55 * 3600
        for s in np.linspace(0, tc, n):
            rows.append((t + s, c, 0.55, v_lo + (v_hi - v_lo) * s / tc, qc + 0.55 * s / 3600, qd))
        t += tc
        qc += 0.55 * tc / 3600
        t += 600
        rows.append((t, c, 0.0, v_hi - 0.02, qc, qd))
        td = cap / i_dis * 3600
        for s in np.linspace(0, td, n):
            rows.append((t + s, c, -i_dis, v_hi - 0.1 - (v_hi - 0.1 - v_lo) * s / td, qc, qd + i_dis * s / 3600))
        t += td
        qd += i_dis * td / 3600
        t += 600
        rows.append((t, c, 0.0, v_lo + 0.3, qc, qd))
    df = pd.DataFrame(rows, columns=["Test_Time(s)", "Cycle_Index", "Current(A)", "Voltage(V)", "Charge_Capacity(Ah)", "Discharge_Capacity(Ah)"])
    df.insert(0, "Data_Point", np.arange(1, len(df) + 1))
    df.insert(2, "Date_Time", [start + timedelta(seconds=float(x - test_time0)) for x in df["Test_Time(s)"]])
    df["Step_Index"] = 1
    df["Internal_Resistance(Ohm)"] = ir if ir is not None else 0.0
    return df


def xlsx_bytes(df: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        pd.DataFrame({"Info": ["Arbin test"]}).to_excel(w, sheet_name="Info", index=False)
        df.to_excel(w, sheet_name="Channel_1-008", index=False)
        pd.DataFrame({"Cycle_Index": [1]}).to_excel(w, sheet_name="Statistics_1-008", index=False)
    return buf.getvalue()


def write_zip(root: Path, cell: str, members: dict[str, bytes]) -> Path:
    p = root / "calce" / f"{cell}.zip"
    p.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(p, "w") as zf:
        for name, raw in members.items():
            zf.writestr(f"{cell}/{name}", raw)
    return p


def caps(n: int, c0: float = 1.12, fade: float = 0.004) -> list[float]:
    return [c0 - fade * k for k in range(n)]


@pytest.fixture
def root(tmp_path: Path) -> Path:
    d1, d2 = datetime(2010, 8, 17, 9), datetime(2010, 8, 20, 9)
    f1 = arbin_cycles(d1, caps(6), i_dis=0.55)
    f2 = arbin_cycles(d2, caps(5, c0=1.12 - 0.004 * 6), i_dis=0.55)
    b1 = xlsx_bytes(f1)  # aynı bayt dizisi: xlsx içindeki zip zaman damgası iki çağrıda farklı olabilir
    write_zip(tmp_path, "CS2_33", {
        "CS2_33_8_20_10.xlsx": xlsx_bytes(f2),  # arşivde sırası karışık
        "CS2_33_8_17_10.xlsx": b1,
        "CS2_33_8_17_10 - Copy.xlsx": b1,  # birebir kopya
        "CS2_33_calibration_8_16_10.xlsx": xlsx_bytes(arbin_cycles(datetime(2010, 8, 16), caps(1))),
        "Thumbs.db": b"\x00\x01",
    })
    write_zip(tmp_path, "CS2_35", {"CS2_35_1_10_11.xlsx": xlsx_bytes(arbin_cycles(datetime(2011, 1, 10), caps(8), i_dis=1.1))})
    return tmp_path


def adapter(root: Path, cells, **kw) -> CalceAdapter:
    return CalceAdapter(root, list(cells), verify_checksums=False, **kw)


# --------------------------------------------------------------------------- yapı ve kronoloji


def test_groups_match_config():
    groups = load_cell_groups()
    assert set(groups.values()) == set(GROUPS)
    assert len(groups) == 15
    cfg = yaml.safe_load(open(ROOT / "configs/cell_groups.yaml", encoding="utf-8"))
    main = {c for g, cs in cfg["calce"].items() if GROUPS[g].main for c in cs}
    assert main == {"CS2_8", "CS2_21", "CS2_33", "CS2_34", "CS2_35", "CS2_36", "CS2_37", "CS2_38"}


def test_files_chronological_cycles_continuous(root):
    ad = adapter(root, ["CS2_33"])
    c = ad.load().cycles
    assert list(c.cycle_index) == list(range(1, 12))
    assert c.source_cycle_id.iloc[0] == "CS2_33_8_17_10:c1" and c.source_cycle_id.iloc[6] == "CS2_33_8_20_10:c1"
    assert c.discharge_capacity_Ah.iloc[0] == pytest.approx(1.12, abs=1e-3)
    assert c.discharge_capacity_Ah.iloc[6] == pytest.approx(1.12 - 0.024, abs=1e-3)  # sayaç birikse de döngü kapasitesi
    assert (np.diff(c.test_time_s) > 0).all()
    q = ad.qc["CS2_33"]
    assert [f["file"] for f in q.files_used] == ["CS2_33_8_17_10.xlsx", "CS2_33_8_20_10.xlsx"]


def test_exclusion_list_with_reasons(root):
    ad = adapter(root, ["CS2_33"])
    ad.load()
    reasons = {e["file"]: e["reason"] for e in ad.qc["CS2_33"].files_excluded}
    assert "aynı içerik" in reasons["CS2_33_8_17_10 - Copy.xlsx"]
    assert "calibration" in reasons["CS2_33_calibration_8_16_10.xlsx"]
    assert reasons["Thumbs.db"] == "veri dosyası değil"


def test_overlapping_file_cycles_dropped(tmp_path):
    a = arbin_cycles(datetime(2010, 8, 17, 9), caps(4), i_dis=0.55)
    # ikinci dosya birinci bitmeden başlıyor: ilk iki döngüsü önceki dosyayla aynı zaman aralığında
    b = arbin_cycles(a["Date_Time"].iloc[len(a) // 2], caps(4), i_dis=0.55)
    write_zip(tmp_path, "CS2_34", {"CS2_34_8_17_10.xlsx": xlsx_bytes(a), "CS2_34_8_18_10.xlsx": xlsx_bytes(b)})
    ad = adapter(tmp_path, ["CS2_34"])
    c = ad.load().cycles
    q = ad.qc["CS2_34"]
    assert q.overlapping_cycles_dropped and all(s.startswith("CS2_34_8_18_10") for s in q.overlapping_cycles_dropped)
    assert len(c) == 4 + 4 - len(q.overlapping_cycles_dropped)
    assert (np.diff(c.test_time_s.dropna()) > 0).all()


def test_cycle_reset_inside_file_reported(tmp_path):
    a = arbin_cycles(datetime(2010, 8, 17), caps(3), i_dis=0.55)
    b = arbin_cycles(a["Date_Time"].iloc[-1] + timedelta(hours=1), caps(2, c0=1.1), i_dis=0.55, test_time0=a["Test_Time(s)"].iloc[-1] + 3600)
    b["Charge_Capacity(Ah)"] += a["Charge_Capacity(Ah)"].iloc[-1]
    b["Discharge_Capacity(Ah)"] += a["Discharge_Capacity(Ah)"].iloc[-1]
    write_zip(tmp_path, "CS2_34", {"CS2_34_8_17_10.xlsx": xlsx_bytes(pd.concat([a, b], ignore_index=True))})
    ad = adapter(tmp_path, ["CS2_34"])
    c = ad.load().cycles
    assert ad.qc["CS2_34"].cycle_resets_within_file == ["CS2_34_8_17_10.xlsx"]
    assert len(c) == 5 and c.source_cycle_id.iloc[3] == "CS2_34_8_17_10:c1"


def test_chronology_conflict_reported(tmp_path):
    early, late = arbin_cycles(datetime(2010, 8, 17), caps(2), i_dis=0.55), arbin_cycles(datetime(2010, 8, 25), caps(2), i_dis=0.55)
    # dosya adları tarihle çelişiyor
    write_zip(tmp_path, "CS2_34", {"CS2_34_8_17_10.xlsx": xlsx_bytes(late), "CS2_34_8_19_10.xlsx": xlsx_bytes(early)})
    ad = adapter(tmp_path, ["CS2_34"])
    ad.load()
    assert ad.qc["CS2_34"].chronology_conflicts


# --------------------------------------------------------------------------- kapasite, birim, protokol


def test_capacity_from_integral_when_column_missing(tmp_path):
    df = arbin_cycles(datetime(2010, 8, 17), caps(3), i_dis=0.55).drop(columns=["Charge_Capacity(Ah)", "Discharge_Capacity(Ah)"])
    write_zip(tmp_path, "CS2_33", {"CS2_33_8_17_10.xlsx": xlsx_bytes(df)})
    ad = adapter(tmp_path, ["CS2_33"])
    c = ad.load().cycles
    assert ad.qc["CS2_33"].capacity_source == {"integral": 3}
    assert c.discharge_capacity_Ah.iloc[0] == pytest.approx(1.12, rel=0.02)


def test_mah_capacity_column_detected_by_integral(tmp_path):
    df = arbin_cycles(datetime(2010, 8, 17), caps(3), i_dis=0.55)
    df["Discharge_Capacity(Ah)"] *= 1000  # başlık Ah diyor ama değerler mAh
    write_zip(tmp_path, "CS2_33", {"CS2_33_8_17_10.xlsx": xlsx_bytes(df)})
    ad = adapter(tmp_path, ["CS2_33"])
    c = ad.load().cycles
    assert c.discharge_capacity_Ah.iloc[0] == pytest.approx(1.12, abs=1e-3)
    assert any("mAh" in n for n in ad.qc["CS2_33"].unit_notes)


def test_capacity_integral_mismatch_flagged(tmp_path):
    df = arbin_cycles(datetime(2010, 8, 17), caps(3), i_dis=0.55)
    m = (df["Cycle_Index"] == 2) & (df["Current(A)"] < 0)
    df.loc[m, "Discharge_Capacity(Ah)"] += np.linspace(0, 0.4, m.sum())
    write_zip(tmp_path, "CS2_33", {"CS2_33_8_17_10.xlsx": xlsx_bytes(df)})
    ad = adapter(tmp_path, ["CS2_33"])
    c = ad.load().cycles
    assert ad.qc["CS2_33"].capacity_integral_mismatch == [2]
    assert c.quality_flag.iloc[1] & QualityFlag.CAPACITY_OUTLIER


def test_partial_cycles_flagged_and_groups_distinguished(tmp_path):
    write_zip(tmp_path, "CS2_24", {"CS2_24_8_17_10.xlsx": xlsx_bytes(arbin_cycles(datetime(2010, 8, 17), caps(4, c0=0.4), i_dis=0.55, partial=True))})
    write_zip(tmp_path, "CS2_35", {"CS2_35_1_10_11.xlsx": xlsx_bytes(arbin_cycles(datetime(2011, 1, 10), caps(4), i_dis=1.1))})
    ad = adapter(tmp_path, ["CS2_24", "CS2_35"])
    b = ad.load()
    part = b.cycles[b.cycles.cell_id == "CS2_24"]
    assert (part.quality_flag & int(QualityFlag.PARTIAL_CYCLE)).all()
    full = b.cycles[b.cycles.cell_id == "CS2_35"]
    assert not (full.quality_flag & int(QualityFlag.PARTIAL_CYCLE)).any()
    assert full.discharge_current_A.median() == pytest.approx(-1.1)
    cells = b.cells.set_index("cell_id")
    assert cells.loc["CS2_24", "notes"].startswith("Ayrı analiz") and cells.loc["CS2_35", "notes"].startswith("Ana deney")
    assert cells.loc["CS2_35", "protocol"].startswith("cc_1C:") and cells.loc["CS2_35", "chemistry"] == "LCO"
    assert cells.loc["CS2_35", "nominal_capacity_Ah"] == 1.1


def test_main_only_selects_cc_cells(root):
    ad = CalceAdapter(root, None, main_only=True, verify_checksums=False)
    assert set(ad.cells) == {"CS2_8", "CS2_21", "CS2_33", "CS2_34", "CS2_35", "CS2_36", "CS2_37", "CS2_38"}


def test_no_fake_temperature_resistance_from_ir_column(root):
    b = adapter(root, ["CS2_35"]).load()
    assert b.cycles.temperature_max_C.isna().all()  # sıcaklık sütunu yok → null
    assert set(b.resistance.method) == {"dc_pulse"} and b.resistance.value_Ohm.iloc[0] == pytest.approx(0.08)


def test_zero_internal_resistance_not_used(tmp_path):
    write_zip(tmp_path, "CS2_35", {"CS2_35_1_10_11.xlsx": xlsx_bytes(arbin_cycles(datetime(2011, 1, 10), caps(3), ir=None))})
    ad = adapter(tmp_path, ["CS2_35"])
    b = ad.load()
    assert len(b.resistance) == 0 and not ad.qc["CS2_35"].has_resistance


def test_recovery_reported_not_smoothed(tmp_path):
    cs = caps(8)
    cs[5] += 0.03
    write_zip(tmp_path, "CS2_35", {"CS2_35_1_10_11.xlsx": xlsx_bytes(arbin_cycles(datetime(2011, 1, 10), cs))})
    ad = adapter(tmp_path, ["CS2_35"])
    c = ad.load().cycles
    assert [r["cycle_index"] for r in ad.qc["CS2_35"].recoveries] == [6]
    assert c.discharge_capacity_Ah.iloc[5] > c.discharge_capacity_Ah.iloc[4]


# --------------------------------------------------------------------------- TXT biçimi


def test_txt_without_cycle_column_and_milli_units(tmp_path):
    df = arbin_cycles(datetime(2010, 8, 17), caps(4), i_dis=0.55)
    txt = pd.DataFrame({
        "Test Time (sec)": df["Test_Time(s)"], "Date": df["Date_Time"].astype(str),
        "Current (mA)": df["Current(A)"] * 1000, "Voltage (mV)": df["Voltage(V)"] * 1000,
    })
    raw = ("Battery test export\nChannel 3\n" + txt.to_csv(sep="\t", index=False)).encode()
    write_zip(tmp_path, "CS2_8", {"CS2_8_8_17_10.txt": raw})
    ad = adapter(tmp_path, ["CS2_8"])
    c = ad.load().cycles
    assert len(c) == 4 and c.source_cycle_id.iloc[0] == "CS2_8_8_17_10:seg1"
    assert c.discharge_capacity_Ah.iloc[0] == pytest.approx(1.12, rel=0.02)
    assert c.discharge_current_A.iloc[0] == pytest.approx(-0.55)
    assert ad.qc["CS2_8"].capacity_source == {"integral": 4}
    assert any("mA" in n for n in ad.qc["CS2_8"].unit_notes)


def test_column_mapping_and_segmentation_units():
    m = map_columns(["Test_Time(s)", "Date_Time", "Cycle_Index", "Current(A)", "Voltage(V)", "Discharge_Capacity(Ah)", "Internal_Resistance(Ohm)"])
    assert m["cycle"] == "Cycle_Index" and m["discharge_cap"] == "Discharge_Capacity(Ah)" and m["ir"] == "Internal_Resistance(Ohm)"
    i = np.array([0, 1, 1, 0, -1, -1, 0, 1, 0, -1, 1, 1])
    assert list(segment_cycles(i)) == [1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 3, 3]
    assert file_date("CS2_35_1_10_11.xlsx") == datetime(2011, 1, 10)
    assert file_date("CS2_35_calibration.xlsx") is None


# --------------------------------------------------------------------------- hatalar, tekrarlanabilirlik, rapor


def test_missing_archive_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="acquire"):
        adapter(tmp_path, ["CS2_33"]).load()


def test_bad_zip_and_missing_columns(tmp_path):
    p = tmp_path / "calce/CS2_33.zip"
    p.parent.mkdir(parents=True)
    p.write_bytes(b"not a zip")
    with pytest.raises(CalceFormatError, match="zip"):
        adapter(tmp_path, ["CS2_33"]).load()
    write_zip(tmp_path, "CS2_34", {"CS2_34_8_17_10.xlsx": xlsx_bytes(pd.DataFrame({"Foo": [1, 2], "Voltage(V)": [3.0, 3.1]}))})
    with pytest.raises(CalceFormatError, match="zorunlu sütunlar"):
        adapter(tmp_path, ["CS2_34"]).load()


def test_unknown_cell_and_checksum(root):
    with pytest.raises(ValueError, match="CS2 hücre listesinde yok"):
        CalceAdapter(root, ["CS2_99"])
    with pytest.raises(CalceFormatError, match="SHA-256"):
        CalceAdapter(root, ["CS2_33"]).load()


def test_deterministic_and_timeseries_valid(root):
    a = adapter(root, ["CS2_33", "CS2_35"]).load(include_timeseries=True)
    b = adapter(root, ["CS2_33", "CS2_35"]).load(include_timeseries=True)
    for name in ("cells", "cycles", "timeseries", "resistance"):
        pd.testing.assert_frame_equal(getattr(a, name), getattr(b, name))
    ts = a.timeseries[(a.timeseries.cell_id == "CS2_33") & (a.timeseries.cycle_index == 7)]
    assert ts.discharge_capacity_Ah.iloc[0] == 0 and ts.discharge_capacity_Ah.max() == pytest.approx(1.096, abs=1e-3)


def test_report(root, tmp_path):
    ad = adapter(root, ["CS2_33", "CS2_35"])
    b = ad.load()
    text = write_report(ad, b, tmp_path / "out").read_text(encoding="utf-8")
    assert "Protokol grupları" in text and "cc_0p5C" in text and "cc_1C" in text
    assert "Dışlanan dosyalar" in text and "calibration" in text
    s = pd.read_csv(tmp_path / "out/calce_summary.csv")
    assert list(s.cycles) == [11, 8] and list(s.full_cycles) == [11, 8]


# --------------------------------------------------------------------------- gerçek veride görülen biçim sorunları


def test_xls_extension_with_xlsx_content_and_unreadable_file_excluded(tmp_path):
    """Gerçek CALCE arşivinde CS2_5_5_15_12.xls aslında xlsx (zip); bozuk tek dosya hücreyi durdurmamalı."""
    good = arbin_cycles(datetime(2010, 8, 17, 9), caps(6), i_dis=0.55)
    write_zip(tmp_path, "CS2_33", {"CS2_33_8_17_10.xls": xlsx_bytes(good), "CS2_33_8_20_10.xlsx": b"PK\x03\x04bozuk"})
    ad = adapter(tmp_path, ["CS2_33"])
    bundle = ad.load()
    assert (bundle.cycles.cell_id == "CS2_33").sum() == 6
    reasons = {f["file"].split("/")[-1]: f["reason"] for f in ad.qc["CS2_33"].files_excluded}
    assert reasons["CS2_33_8_20_10.xlsx"].startswith("okunamadı")


def test_cell_without_usable_files_is_excluded_not_fatal(tmp_path):
    """Gerçek CALCE'de CS2_8/CS2_21 .txt dosyaları farklı biçimde; okunamayan hücre diğerlerini durdurmamalı."""
    write_zip(tmp_path, "CS2_33", {"CS2_33_8_17_10.xlsx": xlsx_bytes(arbin_cycles(datetime(2010, 8, 17, 9), caps(5), i_dis=0.55))})
    write_zip(tmp_path, "CS2_34", {"CS2_34_1_1_10.txt": b"Time,mV,mA\n0,4100,550\n"})
    ad = adapter(tmp_path, ["CS2_33", "CS2_34"])
    bundle = ad.load()
    assert set(bundle.cells.cell_id) == {"CS2_33"}
    assert "kullanılabilir veri dosyası yok" in ad.excluded_cells["CS2_34"]
    assert "ilk satırlar" in ad.qc["CS2_34"].cell_excluded and "Time,mV,mA" in ad.qc["CS2_34"].cell_excluded
    from src.analysis.eda import adapter_exclusions

    ex = adapter_exclusions(ad)
    assert ((ex.level == "cell") & (ex.record == "CS2_34")).any()


def test_several_charge_discharge_pairs_in_one_cycle_index_are_split(tmp_path):
    """Gerçek CS2_3/CS2_9: tek Cycle_Index'te birden çok şarj–deşarj → ~6 Ah'lık 'tek döngü' (SOH %565) üretiyordu."""
    df = arbin_cycles(datetime(2011, 9, 12), caps(4), i_dis=0.55)
    df["Cycle_Index"] = 1  # dört çift aynı döngü numarasında
    write_zip(tmp_path, "CS2_3", {"CS2_3_9_12_11.xlsx": xlsx_bytes(df)})
    ad = adapter(tmp_path, ["CS2_3"])
    c = ad.load().cycles
    assert len(c) == 4
    np.testing.assert_allclose(c.discharge_capacity_Ah, caps(4), atol=2e-3)
    assert list(c.source_cycle_id) == [f"CS2_3_9_12_11:c1s{k}" for k in range(1, 5)]
    assert any("akım segmentlerine bölündü" in n for n in ad.qc["CS2_3"].unit_notes)


def test_single_discharge_per_cycle_index_keeps_cycle_ids(root):
    c = adapter(root, ["CS2_35"]).load().cycles
    assert c.source_cycle_id.iloc[0] == "CS2_35_1_10_11:c1" and len(c) == 8
