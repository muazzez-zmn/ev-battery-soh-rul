"""MIT-Stanford (Severson) adaptörü testleri (#7).

Çekirdek (kimlik, birleştirme, dışlama, şema, yazar ayrımı) ``RawCell`` listeleriyle test edilir;
HDF5 okuyucu ``h5py`` kuruluysa MATLAB 7.3 yapısında üretilen bir dosyayla test edilir (CI'da kurulu).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.data.adapters.severson import (
    AUTHOR_CONTINUATIONS,
    AUTHOR_EXCLUSIONS,
    PULSE_WIDTH_S,
    RawCell,
    SeversonAdapter,
    SeversonFormatError,
    author_split_cells,
    author_split_manifest,
    build,
    read_batch,
)
from src.data.schema import QualityFlag, validate_bundle
from src.splits import DataAccessGuard, ProtocolError

FILE = {1: "severson_2017-05-12", 2: "severson_2017-06-30", 3: "severson_2018-04-12"}
COUNTS = {1: 46, 2: 48, 3: 46}  # dosyalardaki kayıt sayıları (124 + 5 devam + 11 dışlanan)


def summary(n: int, q0: float = 1.07, fade: float = 0.0004, first_cycle: int = 1, ir: float = 0.017) -> dict:
    k = np.arange(n)
    return {"cycle": (first_cycle + k).astype(float), "QDischarge": q0 - fade * k, "QCharge": q0 - fade * k + 0.002,
            "IR": np.full(n, ir), "Tmax": np.full(n, 35.0), "Tavg": np.full(n, 32.0), "Tmin": np.full(n, 30.0),
            "chargetime": np.full(n, 10.0)}


def cycle_arrays(q: float, minutes: bool = True, c_rate: bool = False) -> dict:
    t_ch, t_dis = np.linspace(0, 10, 20), 12 + np.linspace(0, 15, 25)  # dakika
    t = np.concatenate([t_ch, t_dis])
    i_dis = -4.0 if c_rate else -4.4
    i = np.concatenate([np.full(20, 4.0 if c_rate else 4.4), np.full(25, i_dis)])
    return {"t": t if minutes else t * 60, "I": i, "V": np.concatenate([np.linspace(3.0, 3.6, 20), np.linspace(3.3, 2.0, 25)]),
            "T": np.full(45, 31.0), "Qc": np.concatenate([np.linspace(0, q, 20), np.full(25, q)]),
            "Qd": np.concatenate([np.zeros(20), np.linspace(0, q, 25)]), "Qdlin": np.linspace(0, q, 1000)}


def make_raw(n_cycles: int = 12, barcodes: bool = True, with_cycles: bool = False, c_rate: bool = False) -> list[RawCell]:
    child_of = AUTHOR_CONTINUATIONS
    parent_barcode = {}
    raw = []
    for b in (1, 2, 3):
        for i in range(COUNTS[b]):
            key = f"b{b}c{i}"
            bc = f"EL{b}{i:03d}" if barcodes else None
            if key in child_of and barcodes:
                bc = parent_barcode[child_of[key]]
            if barcodes:
                parent_barcode[key] = bc
            first = 2 if b == 1 else 1  # batch notu: 2017-05-12'de 1. döngü struct'ta yok
            s = summary(n_cycles, q0=1.07 - 0.001 * (i % 7), first_cycle=first)
            cyc = [cycle_arrays(q, c_rate=c_rate) for q in s["QDischarge"]] if with_cycles else None
            raw.append(RawCell(b, i, bc, float(i + 1), f"5.4C(70%)-3C" if i % 2 else "3.6C(80%)-3.6C",
                               float(500 + i), s, cyc, FILE[b]))
    return raw


@pytest.fixture(scope="module")
def built():
    return build(make_raw())


# --------------------------------------------------------------------------- sayımlar, kimlik, birleştirme


def test_counts_are_reported_not_assumed(built):
    bundle, manifest, qc = built
    assert qc.file_counts == {FILE[1]: 46, FILE[2]: 48, FILE[3]: 46}
    assert qc.counts == {"paper": 124, "raw_records": 140, "physical_cells": 135, "included": 124, "excluded": 11}
    assert bundle.cells.shape[0] == 124 and validate_bundle(bundle).ok


def test_continuations_merged_by_verified_barcode(built):
    bundle, manifest, qc = built
    assert {i["check"] for i in qc.identity} == {"barkod eşleşti"} and len(qc.identity) == 5
    row = manifest.set_index("segments").loc["b1c0+b2c7"]
    cid = row["canonical_cell_id"]
    c = bundle.cycles[bundle.cycles.cell_id == cid]
    assert len(c) == 24 and list(c.cycle_index) == list(range(1, 25))
    assert c.source_cycle_id.iloc[0] == "b1c0:2" and c.source_cycle_id.iloc[12] == "b2c7:1"
    assert c.quality_flag.iloc[12] & int(QualityFlag.RESUMED)
    assert bundle.cells.set_index("cell_id").loc[cid, "notes"].startswith("parçalar b1c0+b2c7")
    assert bundle.cells.cell_id.is_unique


def test_one_physical_cell_never_split_across_ids(built):
    bundle, manifest, _ = built
    for child in AUTHOR_CONTINUATIONS:
        assert not manifest["segments"].str.fullmatch(child).any()  # devam parçası tek başına hücre değil


def test_barcode_mismatch_stops_merge():
    raw = make_raw()
    next(c for c in raw if c.key == "b2c8").barcode = "BAŞKA"
    with pytest.raises(SeversonFormatError, match="barkodlar farklı"):
        build(raw)


def test_without_barcodes_falls_back_to_author_list():
    bundle, manifest, qc = build(make_raw(barcodes=False))
    assert {i["check"] for i in qc.identity} == {"barkod yok; yazar listesine dayanıldı"}
    assert "b1c0" in set(bundle.cells.cell_id)


def test_undocumented_barcode_repeat_reported():
    raw = make_raw()
    next(c for c in raw if c.key == "b3c5").barcode = next(c for c in raw if c.key == "b2c30").barcode
    _, _, qc = build(raw)
    assert ["b2c30", "b3c5"] in qc.undocumented_barcode_repeats


# --------------------------------------------------------------------------- dışlama ve hedef tarafı


def test_author_exclusions_listed_with_reason(built):
    bundle, manifest, _ = built
    ex = manifest[manifest.status == "excluded"]
    assert set(ex.segments) == set(AUTHOR_EXCLUSIONS)
    assert ex.reason.str.startswith("yazarlar:").all()
    assert not bundle.cells.cell_id.isin(ex.canonical_cell_id).any()


def test_exclude_none_keeps_all_cells():
    bundle, manifest, qc = build(make_raw(), exclude="none")
    assert qc.counts["included"] == 135 and len(bundle.cells) == 135


def test_cycle_life_only_on_target_side(built):
    bundle, manifest, _ = built
    assert "cycle_life" not in " ".join(bundle.cells.columns) + " ".join(bundle.cycles.columns)
    m = manifest.set_index("segments")
    assert m.loc["b1c0+b2c7", "author_cycle_life_after_merge"] == 500 + 662  # yazarların sabit ekleme uzunluğu, yalnız karşılaştırma


# --------------------------------------------------------------------------- yazar ayrımı ve test kilidi


def test_author_split_reproduced_and_locked(built):
    _, manifest, _ = built
    s = author_split_cells(manifest)
    assert (len(s["train"]), len(s["primary_test"]), len(s["secondary_test"])) == (41, 43, 40)
    first = manifest.set_index("segments").loc["b1c0+b2c7", "canonical_cell_id"]
    assert s["primary_test"][0] == first  # konum 0 birincil testte
    b3 = set(manifest[manifest.segments.str.startswith("b3") & (manifest.status != "excluded")].canonical_cell_id)
    assert set(s["secondary_test"]) == b3
    m = author_split_manifest(manifest)
    g = DataAccessGuard(m, fold=0)
    df = pd.DataFrame({"dataset_id": "severson", "cell_id": s["primary_test"][:2] + s["train"][:2], "y": [1, 2, 3, 4]})
    assert len(g.train(df)) == 2
    with pytest.raises(ProtocolError):
        g.test(df)


def test_author_split_refuses_wrong_count():
    raw = [c for c in make_raw() if c.key != "b2c40"]
    _, manifest, _ = build(raw)
    with pytest.raises(SeversonFormatError, match="124 hücre ister; elde 123"):
        author_split_cells(manifest)


# --------------------------------------------------------------------------- kalite ve birimler


def test_invalid_capacity_jumps_ir_and_pulse_width():
    raw = make_raw()
    c = next(x for x in raw if x.key == "b3c0")
    c.summary["QDischarge"][3] = 0.0
    c.summary["QDischarge"][6] += 0.05
    c.summary["IR"][2] = 0.0
    bundle, manifest, qc = build(raw)
    cid = c.barcode
    cy = bundle.cycles[bundle.cycles.cell_id == cid]
    assert pd.isna(cy.discharge_capacity_Ah.iloc[3]) and cy.quality_flag.iloc[3] & int(QualityFlag.MISSING_MEASUREMENT)
    assert 7 in qc.per_cell[cid]["capacity_jumps"]
    r = bundle.resistance[bundle.resistance.cell_id == cid]
    assert 3 not in set(r.cycle_index) and qc.per_cell[cid]["ir_missing"] == 1
    assert set(r.pulse_width_s) == {PULSE_WIDTH_S[3]}
    assert cy.charge_time_s.iloc[0] == 600  # dakika → saniye


def test_summary_length_mismatch_reported():
    raw = make_raw()
    c = next(x for x in raw if x.key == "b2c1")
    c.summary["IR"] = c.summary["IR"][:-2]
    bundle, _, qc = build(raw)
    assert qc.per_cell[c.barcode]["summary_length_mismatch"]
    assert (bundle.cycles.cell_id == c.barcode).sum() == 10


@pytest.mark.parametrize("c_rate", [False, True])
def test_timeseries_units_inferred(c_rate):
    raw = make_raw(n_cycles=4, with_cycles=True, c_rate=c_rate)
    bundle, _, qc = build(raw, include_timeseries=True)
    ts = bundle.timeseries
    one = ts[(ts.cell_id == ts.cell_id.iloc[0]) & (ts.cycle_index == 1)]
    assert one.elapsed_time_s.max() == pytest.approx(27 * 60)
    assert one[one.step_type == "discharge"].current_A.median() == pytest.approx(-4.4)
    assert ("C-oranı" in qc.units["I"]) == c_rate and "dakika" in qc.units["t"]
    assert one.discharge_capacity_Ah.max() == pytest.approx(1.07, abs=0.01)
    assert validate_bundle(bundle).ok


def test_deterministic():
    a, ma, _ = build(make_raw())
    b, mb, _ = build(make_raw())
    for name in ("cells", "cycles", "resistance"):
        pd.testing.assert_frame_equal(getattr(a, name), getattr(b, name))
    pd.testing.assert_frame_equal(ma, mb)


def test_adapter_load_uses_shared_validation():
    ad = SeversonAdapter(raw=make_raw(), verify_checksums=False)
    bundle = ad.load()
    assert ad.report.ok and len(bundle.cells) == 124 and ad.cell_manifest is not None


# --------------------------------------------------------------------------- HDF5 okuyucu (h5py gerekir)


def _write_h5(path, cells: list[RawCell]):
    h5py = pytest.importorskip("h5py")
    with h5py.File(path, "w") as f:
        refs = f.create_group("#refs#")
        b = f.create_group("batch")
        n = len(cells)
        counter = iter(range(10**9))
        ref = lambda data: refs.create_dataset(f"r{next(counter)}", data=data).ref  # noqa: E731
        chars = lambda s: np.array([[ord(ch)] for ch in s], dtype="uint16")  # noqa: E731  MATLAB char → uint16, sütun
        for k in ("summary", "cycles", "cycle_life", "policy_readable", "barcode", "channel_id"):
            b.create_dataset(k, (n, 1), dtype=h5py.ref_dtype)
        for i, c in enumerate(cells):
            sg = refs.create_group(f"s{i}")
            for k, v in c.summary.items():
                sg.create_dataset(k, data=np.atleast_2d(v))
            b["summary"][i, 0] = sg.ref
            b["cycle_life"][i, 0] = ref(np.array([[c.cycle_life]]))
            b["policy_readable"][i, 0] = ref(chars(c.policy))
            b["barcode"][i, 0] = ref(chars(c.barcode))
            b["channel_id"][i, 0] = ref(np.array([[c.channel_id]]))
            cg = refs.create_group(f"c{i}")
            fields = list((c.cycles or [{}])[0])
            for k in fields:
                cg.create_dataset(k, (len(c.cycles), 1), dtype=h5py.ref_dtype)
                for j, cyc in enumerate(c.cycles):
                    cg[k][j, 0] = ref(np.atleast_2d(cyc[k]))
            b["cycles"][i, 0] = cg.ref


def test_hdf5_reader_roundtrip(tmp_path):
    cells = [RawCell(2, i, f"EL9{i}", float(i + 1), "4C(80%)-4C", 800.0 + i, summary(5), [cycle_arrays(1.0) for _ in range(5)], FILE[2])
             for i in range(3)]
    p = tmp_path / "2017-06-30_batchdata_updated_struct_errorcorrect.mat"
    _write_h5(p, cells)
    got = read_batch(p, include_cycles=True)
    assert [g.key for g in got] == ["b2c0", "b2c1", "b2c2"]
    assert got[1].barcode == "EL91" and got[1].policy == "4C(80%)-4C" and got[1].channel_id == 2.0 and got[1].cycle_life == 801.0
    np.testing.assert_allclose(got[0].summary["QDischarge"], cells[0].summary["QDischarge"])
    assert len(got[0].cycles) == 5 and len(got[0].cycles[0]["Qdlin"]) == 1000


def test_hdf5_reader_errors(tmp_path):
    h5py = pytest.importorskip("h5py")
    p = tmp_path / "2018-04-12_batchdata_updated_struct_errorcorrect.mat"
    with h5py.File(p, "w") as f:
        f.create_group("other")
    with pytest.raises(SeversonFormatError, match="'batch' yapısı yok"):
        read_batch(p)
    bad = tmp_path / "2018-04-12_bad.mat"
    bad.write_bytes(b"MATLAB 5.0 MAT-file")
    with pytest.raises(SeversonFormatError, match="HDF5"):
        read_batch(bad)
    other = tmp_path / "foo.mat"
    other.write_bytes(b"x")
    with pytest.raises(SeversonFormatError, match="batch tarihi"):
        read_batch(other)


def test_numeric_barcode_field_is_not_decoded_as_characters():
    """Gerçek dosyada barcode alanı karakter kodu değil büyük bir sayıydı: chr() hatası veriyordu."""
    from src.data.adapters.severson import _chars

    assert _chars(np.array([[69.0], [76.0], [48.0], [0.0]])) == "EL0"
    assert _chars(np.array([[3.9e12]])) == "3900000000000"
    assert _chars(np.array([], dtype=float)) is None
    # Gerçek dosya: barkod MATLAB string nesnesi; [0xDD000000, 2, 1, 1, k, 1] başvurusu metin değildir
    assert _chars(np.array([[3707764736.0], [2], [1], [1], [8], [1]])) is None
