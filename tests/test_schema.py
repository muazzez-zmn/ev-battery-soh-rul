from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.data.adapters.base import BaseAdapter
from src.data.adapters.synthetic import SyntheticAdapter
from src.data.examples import example_bundle
from src.data.schema import (
    TABLES,
    CellBundle,
    QualityFlag,
    SchemaError,
    missingness_mask,
    render_data_dictionary,
    validate_bundle,
    validate_table,
)
from src.data.units import convert, normalize_current_sign

ROOT = Path(__file__).resolve().parents[1]


def _errors(df, table):
    return validate_table(df, TABLES[table]).errors


# ----------------------------------------------------------------- birimler


def test_unit_conversions():
    assert convert([1100.0], "mAh", "Ah")[0] == pytest.approx(1.1)
    assert convert([303.15], "K", "degC")[0] == pytest.approx(30.0)
    assert convert([30.0], "ms", "s")[0] == pytest.approx(0.03)
    assert convert([2.0], "min", "s")[0] == pytest.approx(120.0)
    assert convert([16.8], "mOhm", "Ohm")[0] == pytest.approx(0.0168)
    assert convert(pd.Series([3960.0]), "As", "Ah").iloc[0] == pytest.approx(1.1)
    with pytest.raises(KeyError, match="Tanımsız"):
        convert([1.0], "Wh", "Ah")


def test_current_sign_normalization():
    # Deşarjı pozitif kaydeden bir kaynak → işaret çevrilir
    assert list(normalize_current_sign(np.array([2.0, -1.5]), discharge_is_negative=False)) == [-2.0, 1.5]
    assert list(normalize_current_sign(np.array([-2.0]), discharge_is_negative=True)) == [-2.0]


# ----------------------------------------------------------------- geçerli örnekler


def test_examples_and_synthetic_adapter_are_valid():
    rep = validate_bundle(example_bundle())
    assert rep.ok, rep.errors
    bundle = SyntheticAdapter(n_cells=3, max_cycles=30).load(include_timeseries=True)
    assert set(bundle.tables()) == {"cells", "cycles", "timeseries", "resistance"}


def test_example_csvs_are_up_to_date():
    for name, df in example_bundle().tables().items():
        on_disk = pd.read_csv(ROOT / "docs" / "examples" / f"{name}.csv")
        assert list(on_disk.columns) == list(df.columns), name
        assert len(on_disk) == len(df), name


def test_data_dictionary_is_up_to_date():
    doc = (ROOT / "docs" / "data_dictionary.md").read_text(encoding="utf-8")
    assert doc == render_data_dictionary(), "python -m src.data.schema > docs/data_dictionary.md çalıştırın"


# ----------------------------------------------------------------- hatalar yakalanıyor mu


@pytest.fixture
def ex():
    return example_bundle()


def test_missing_column(ex):
    assert any("eksik sütunlar" in e for e in _errors(ex.cells.drop(columns="protocol"), "cells"))


def test_non_nullable_null(ex):
    df = ex.cells.copy()
    df.loc[0, "nominal_capacity_Ah"] = np.nan
    assert any("null olamaz" in e for e in _errors(df, "cells"))


def test_unknown_must_be_null_not_sentinel(ex):
    df = ex.cells.copy()
    df.loc[0, "chemistry"] = "unknown"
    assert any("null kullanın" in e for e in _errors(df, "cells"))
    df = ex.cycles.copy()
    df.loc[0, "temperature_max_C"] = -999.0
    assert any("sentinel" in e for e in _errors(df, "cycles"))


def test_unit_error_is_caught_by_range(ex):
    df = ex.cells.copy()
    df.loc[1, "nominal_capacity_Ah"] = 1100.0  # mAh yanlışlıkla Ah sütununa yazılmış
    assert any("birim hatası" in e for e in _errors(df, "cells"))
    ts = ex.timeseries.copy()
    ts["voltage_V"] = ts["voltage_V"] * 1000  # mV
    assert any("voltage_V" in e for e in _errors(ts, "timeseries"))


def test_disallowed_category(ex):
    df = ex.cells.copy()
    df.loc[0, "chemistry"] = "LiCoO2"  # kanonik kod LCO olmalı
    assert any("izin verilmeyen" in e for e in _errors(df, "cells"))


def test_duplicate_primary_key(ex):
    df = pd.concat([ex.cycles, ex.cycles.iloc[[0]]], ignore_index=True)
    assert any("tekil değil" in e for e in _errors(df, "cycles"))


def test_cycle_index_must_be_contiguous_and_time_ordered(ex):
    second = (ex.cycles.cell_id == "B0005") & (ex.cycles.cycle_index == 2)
    first = (ex.cycles.cell_id == "B0005") & (ex.cycles.cycle_index == 1)
    df = ex.cycles.copy()
    df.loc[second, "cycle_index"] = 3  # 1, 3: boşluk
    assert any("kesintisiz" in e for e in _errors(df, "cycles"))
    df = ex.cycles.copy()
    df.loc[second, "cycle_index"] = 0
    assert any("artan değil" in e or "< 1" in e for e in _errors(df, "cycles"))
    df = ex.cycles.copy()
    df.loc[second, "start_time_utc"] = df.loc[first, "start_time_utc"].item() - pd.Timedelta(hours=1)
    assert any("zaman sıralaması" in e for e in _errors(df, "cycles"))


def test_datetime_must_be_utc(ex):
    df = ex.cycles.copy()
    df["start_time_utc"] = df["start_time_utc"].dt.tz_localize(None)
    assert any("UTC" in e for e in _errors(df, "cycles"))


def test_timeseries_time_order_and_current_sign(ex):
    ts = ex.timeseries.copy()
    ts.loc[3, "elapsed_time_s"] = 10.0
    assert any("azalıyor" in e for e in _errors(ts, "timeseries"))
    ts = ex.timeseries.copy()
    ts.loc[ts.step_type == "discharge", "current_A"] *= -1  # deşarj pozitif kaydedilmiş
    assert any("işaret kuralı" in e for e in _errors(ts, "timeseries"))


def test_resistance_methods_are_kept_separate(ex):
    r = ex.resistance
    assert set(r["method"]) == {"dc_pulse", "eis_re", "eis_rct"}
    bad = r.copy()
    bad.loc[bad.method == "eis_re", "pulse_width_s"] = 0.03
    assert any("pulse_width_s" in e for e in _errors(bad, "resistance"))
    bad = r.copy()
    bad.loc[0, "method"] = "resistance"  # yöntemi belirsiz direnç kabul edilmez
    assert any("izin verilmeyen" in e for e in _errors(bad, "resistance"))


def test_referential_integrity(ex):
    cyc = ex.cycles[ex.cycles.cell_id != "EXAMPLE_BARCODE_01"]
    rep = validate_bundle(CellBundle(ex.cells, cyc, ex.timeseries, ex.resistance))
    assert any("cycles tablosunda olmayan" in e for e in rep.errors)


def test_missingness_mask(ex):
    m = missingness_mask(ex.cells, ["chemistry", "ambient_temperature_C"])
    assert list(m.columns) == ["chemistry__missing", "ambient_temperature_C__missing"]
    assert m.loc[ex.cells.cell_id == "B0005", "chemistry__missing"].item()
    assert not m.loc[ex.cells.cell_id == "CS2_35", "chemistry__missing"].item()


def test_quality_flags_are_bitmask():
    flag = QualityFlag.PARTIAL_CYCLE | QualityFlag.NON_AGING
    assert int(flag) == 20 and QualityFlag.NON_AGING in flag


# ----------------------------------------------------------------- adaptör sözleşmesi


class _BrokenAdapter(BaseAdapter):
    dataset_id = "nasa"

    def _read(self, include_timeseries):
        b = example_bundle()
        b.cycles.loc[0, "discharge_capacity_Ah"] = 1856.0  # mAh
        return CellBundle(b.cells, b.cycles)


class _WrongIdAdapter(BaseAdapter):
    dataset_id = "calce"

    def _read(self, include_timeseries):
        b = example_bundle()
        return CellBundle(b.cells, b.cycles, resistance=b.resistance)


def test_every_adapter_goes_through_the_same_validator():
    with pytest.raises(SchemaError, match="birim hatası"):
        _BrokenAdapter().load()
    with pytest.raises(SchemaError, match="başka dataset_id"):
        _WrongIdAdapter().load()
    adapter = _BrokenAdapter()
    adapter.load(strict=False)
    assert adapter.report is not None and not adapter.report.ok


def test_sentinel_check_skips_time_and_counter_columns():
    """Gerçek NASA verisinde elapsed_time_s = 9999.0 geçerli bir ölçüm; süre ve sayaç sütunları sentinel sayılmaz."""
    from src.data.schema import TIMESERIES, conform, validate_table

    row = dict(dataset_id="nasa", cell_id="B0005", cycle_index=1, sample_index=9999, elapsed_time_s=9999.0,
               voltage_V=3.9, current_A=-2.0, step_type="discharge")
    df = conform(pd.DataFrame([row]), TIMESERIES)
    rep = validate_table(df, TIMESERIES)
    assert not [e for e in rep.errors if "sentinel" in e]
    df.loc[0, "voltage_V"] = 9999.0
    assert [e for e in validate_table(df, TIMESERIES).errors if "sentinel" in e]


def test_conform_types_fully_empty_numeric_columns():
    """Gerçek CALCE'de tüm hücrelerin direnç tablosu boşken value_Ohm 'object' kalıyor ve doğrulama düşüyordu."""
    from src.data.schema import RESISTANCE, conform, validate_table

    empty = pd.DataFrame(columns=[c.name for c in RESISTANCE.columns])
    df = conform(pd.concat([empty, empty], ignore_index=True), RESISTANCE)
    assert df["value_Ohm"].dtype == "float64"
    assert not validate_table(df, RESISTANCE).errors


def test_conform_types_numeric_columns_after_empty_and_filled_concat():
    """Direnci olmayan (boş, object) ve olan (float) hücre tablolarının birleşimi doğrulamadan geçmeli."""
    import warnings

    from src.data.schema import RESISTANCE, conform, validate_table

    empty = pd.DataFrame(columns=[c.name for c in RESISTANCE.columns])
    filled = pd.DataFrame([{"dataset_id": "calce", "cell_id": "CS2_33", "cycle_index": 1, "measurement_id": 0, "method": "dc_pulse",
                            "value_Ohm": 0.08, "frequency_Hz": np.nan, "soc_pct": np.nan, "pulse_width_s": np.nan,
                            "measured_at_utc": pd.NaT}])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FutureWarning)
        both = pd.concat([empty, filled], ignore_index=True)
    df = conform(both, RESISTANCE)
    assert df["value_Ohm"].dtype == "float64" and df["cycle_index"].dtype == "int64"
    assert not validate_table(df, RESISTANCE).errors
    bad = both.copy()
    bad["value_Ohm"] = ["yok"]
    bad["value_Ohm"] = bad["value_Ohm"].astype(object)
    assert conform(bad, RESISTANCE)["value_Ohm"].dtype != "float64"  # metin sessizce sayıya çevrilmez
