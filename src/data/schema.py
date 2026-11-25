"""Ortak batarya veri şeması ve doğrulayıcı.

Dört tablo vardır:

- ``cells``       — hücre başına bir satır (meta veri)
- ``cycles``      — hücre × döngü başına bir satır (özet büyüklükler)
- ``timeseries``  — döngü içi ölçüm örnekleri
- ``resistance``  — iç direnç ölçümleri; **yönteme göre ayrı** satırlar (DC darbe, EIS Re, EIS Rct …)

Tasarım ilkeleri:

1. Bilinmeyen değer tahmin edilmez; ``null`` (NaN/NA) kalır. Sentinel değerler (ör. ``-999``,
   ``"unknown"``) yasaktır; :func:`missingness_mask` eksiklik maskesini üretir.
2. Birimler :mod:`src.data.units` sözleşmesine uyar; olası birim hataları aralık kontrolleriyle yakalanır.
3. EIS tabanlı dirençler (Re, Rct) ile DC darbe direnci aynı değişken sayılmaz; ``method`` sütunu
   ayırt eder ve öznitelik çıkarımı yalnızca tek bir yöntemi seçebilir.
4. Bütün adaptörler aynı :func:`validate_bundle` fonksiyonundan geçer.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Iterable

import numpy as np
import pandas as pd

SCHEMA_VERSION = "1.0.0"


class QualityFlag(enum.IntFlag):
    """Döngü kalite bayrakları (bit maskesi). 0 = sorun tespit edilmedi."""

    OK = 0
    MISSING_MEASUREMENT = 1  # döngüde beklenen bir ölçüm (ör. kapasite) eksik
    CAPACITY_OUTLIER = 2  # kapasite komşu döngülerle tutarsız
    PARTIAL_CYCLE = 4  # tam şarj/deşarj değil (kısmi SOC aralığı, erken kesilme)
    DUPLICATE = 8  # başka bir kaynak kaydının kopyası
    NON_AGING = 16  # kalibrasyon, karakterizasyon, referans vb. yaşlandırma dışı döngü
    TIME_DISCONTINUITY = 32  # zaman sıçraması, sıfırlanma veya uzun duraklama
    RESUMED = 64  # testin durdurulup yeniden başlatıldığı ilk döngü
    SOURCE_ANNOTATED = 128  # kaynak tarafından hatalı/şüpheli olarak işaretlenmiş


ALL_FLAGS = int(sum(QualityFlag))


@dataclass(frozen=True)
class Column:
    name: str
    dtype: str  # "string" | "int" | "float" | "bool" | "datetime"
    description: str
    unit: str | None = None
    nullable: bool = False
    allowed: tuple | None = None
    min: float | None = None
    max: float | None = None


@dataclass(frozen=True)
class TableSchema:
    name: str
    description: str
    columns: tuple[Column, ...]
    primary_key: tuple[str, ...]
    order_by: tuple[str, ...] = ()
    notes: tuple[str, ...] = field(default_factory=tuple)

    @property
    def column_names(self) -> list[str]:
        return [c.name for c in self.columns]

    def column(self, name: str) -> Column:
        return next(c for c in self.columns if c.name == name)


DATASETS = ("nasa", "calce", "severson", "synthetic")
CHEMISTRIES = ("LCO", "LFP", "NMC", "NCA", "LMO")
FORM_FACTORS = ("cylindrical_18650", "prismatic", "pouch", "coin")
CYCLE_TYPES = ("cycle", "charge", "discharge", "impedance", "reference")
STEP_TYPES = ("charge", "discharge", "rest", "other")
RESISTANCE_METHODS = ("dc_pulse", "dc_ir_tester", "eis_re", "eis_rct", "eis_z_at_freq")

_ID = Column("dataset_id", "string", "Veri seti kimliği", allowed=DATASETS)
_CELL = Column("cell_id", "string", "Veri seti içinde tekil fiziksel hücre kimliği (ör. B0005, CS2_35, barkod)")
_CYC = Column("cycle_index", "int", "Hücre içinde 1'den başlayan, kesintisiz artan döngü sırası (ortak şemanın sırası)", min=1)

CELLS = TableSchema(
    name="cells",
    description="Fiziksel hücre başına bir satır.",
    primary_key=("dataset_id", "cell_id"),
    columns=(
        _ID,
        _CELL,
        Column("chemistry", "string", "Katot kimyası; kaynak belirtmiyorsa null (tahmin edilmez)", nullable=True, allowed=CHEMISTRIES),
        Column("nominal_capacity_Ah", "float", "Üretici / kaynak nominal kapasitesi", "Ah", min=0.01, max=500),
        Column("form_factor", "string", "Hücre biçimi", nullable=True, allowed=FORM_FACTORS),
        Column("manufacturer_model", "string", "Üretici ve model (biliniyorsa)", nullable=True),
        Column("batch_id", "string", "Deney grubu / batch / alt arşiv", nullable=True),
        Column("protocol", "string", "Çevrim protokolünün kısa, makinece gruplanabilir tanımı (ör. 'cc_discharge_1C')"),
        Column("ambient_temperature_C", "float", "Hedef ortam sıcaklığı; değişken veya bilinmiyorsa null", "degC", nullable=True, min=-40, max=80),
        Column("source_files", "string", "Kaynak dosya(lar), ';' ile ayrılmış (data_manifest.csv file_id değerleri)"),
        Column("notes", "string", "Serbest metin notlar", nullable=True),
    ),
)

CYCLES = TableSchema(
    name="cycles",
    description="Hücre × döngü başına bir satır. Kapasite etiketleri bu tablodan türetilir.",
    primary_key=("dataset_id", "cell_id", "cycle_index"),
    order_by=("dataset_id", "cell_id", "cycle_index"),
    columns=(
        _ID,
        _CELL,
        _CYC,
        Column("source_cycle_id", "string", "Kaynaktaki döngü kimliği veya konumu (izlenebilirlik için)"),
        Column("cycle_type", "string", "Döngü türü", allowed=CYCLE_TYPES),
        Column("start_time_utc", "datetime", "Döngünün başladığı ölçüm zamanı (UTC); kaynakta yoksa null", nullable=True),
        Column("test_time_s", "float", "Testin başından itibaren döngü başlangıcı", "s", nullable=True, min=0),
        Column("charge_capacity_Ah", "float", "Döngüdeki şarj kapasitesi", "Ah", nullable=True, min=0, max=500),
        Column("discharge_capacity_Ah", "float", "Döngüdeki deşarj kapasitesi", "Ah", nullable=True, min=0, max=500),
        Column("charge_time_s", "float", "Şarj süresi", "s", nullable=True, min=0),
        Column("discharge_time_s", "float", "Deşarj süresi", "s", nullable=True, min=0),
        Column("discharge_current_A", "float", "Deşarjın temsilî (medyan) akımı; işaret kuralı gereği ≤ 0", "A", nullable=True, min=-500, max=0),
        Column("temperature_mean_C", "float", "Döngü boyunca ortalama hücre sıcaklığı", "degC", nullable=True, min=-40, max=100),
        Column("temperature_max_C", "float", "Döngü boyunca en yüksek hücre sıcaklığı", "degC", nullable=True, min=-40, max=100),
        Column("ambient_temperature_C", "float", "Döngü sırasındaki ortam sıcaklığı (değişken protokoller için)", "degC", nullable=True, min=-40, max=80),
        Column("quality_flag", "int", "QualityFlag bit maskesi; 0 = sorun yok", min=0, max=ALL_FLAGS),
    ),
    notes=(
        "Kapasite (charge/discharge_capacity_Ah) SOH etiketinin kaynağıdır; model girdisi olarak kullanılmaz (#8, #11).",
        "cycle_index ortak şemanın sırasıdır; kaynakta atlanan veya birleştirilen döngüler source_cycle_id ile izlenir.",
    ),
)

TIMESERIES = TableSchema(
    name="timeseries",
    description="Döngü içi ölçüm örnekleri.",
    primary_key=("dataset_id", "cell_id", "cycle_index", "sample_index"),
    order_by=("dataset_id", "cell_id", "cycle_index", "sample_index"),
    columns=(
        _ID,
        _CELL,
        _CYC,
        Column("sample_index", "int", "Döngü içinde 0'dan başlayan örnek sırası", min=0),
        Column("elapsed_time_s", "float", "Döngü başından geçen süre; döngü içinde azalmaz", "s", min=0),
        Column("voltage_V", "float", "Hücre uç gerilimi", "V", min=0, max=5.0),
        Column("current_A", "float", "Hücre akımı. İşaret kuralı: şarj > 0, deşarj < 0, dinlenme ≈ 0", "A", min=-500, max=500),
        Column("temperature_C", "float", "Hücre yüzey sıcaklığı; ölçülmediyse null", "degC", nullable=True, min=-40, max=100),
        Column("step_type", "string", "Adım türü (akım işaretinden veya kaynak adım bilgisinden)", allowed=STEP_TYPES),
        Column("charge_capacity_Ah", "float", "Döngü içi birikimli şarj kapasitesi", "Ah", nullable=True, min=0, max=500),
        Column("discharge_capacity_Ah", "float", "Döngü içi birikimli deşarj kapasitesi", "Ah", nullable=True, min=0, max=500),
    ),
    notes=(
        "Akım işaret kuralı: şarj pozitif, deşarj negatif. Kaynak tersini kullanıyorsa adaptör units.normalize_current_sign ile çevirir.",
        "step_type = 'charge' satırlarında akım ≥ −tolerans, 'discharge' satırlarında ≤ +tolerans olmalıdır.",
    ),
)

RESISTANCE = TableSchema(
    name="resistance",
    description="İç direnç ölçümleri; her ölçüm yöntemi ayrı satırdır ve birbirinin yerine kullanılmaz.",
    primary_key=("dataset_id", "cell_id", "cycle_index", "method", "measurement_id"),
    order_by=("dataset_id", "cell_id", "cycle_index", "method", "measurement_id"),
    columns=(
        _ID,
        _CELL,
        Column("cycle_index", "int", "Ölçümün ait olduğu / hemen öncesindeki döngü (cycles.cycle_index)", min=1),
        Column("measurement_id", "int", "Aynı döngü ve yöntem için ölçüm sırası", min=0),
        Column("method", "string", "Ölçüm yöntemi", allowed=RESISTANCE_METHODS),
        Column("value_Ohm", "float", "Direnç değeri", "Ohm", min=0, max=10),
        Column("frequency_Hz", "float", "Yalnız eis_z_at_freq için ölçüm frekansı", "Hz", nullable=True, min=0),
        Column("soc_pct", "float", "Ölçümün yapıldığı yaklaşık SOC; bilinmiyorsa null", "%", nullable=True, min=0, max=100),
        Column("pulse_width_s", "float", "DC darbe genişliği (yalnız dc_pulse)", "s", nullable=True, min=0),
        Column("measured_at_utc", "datetime", "Ölçüm zamanı", nullable=True),
    ),
    notes=(
        "Severson iç direnci dc_pulse; NASA Re/Rct ise EIS model parametreleridir (eis_re, eis_rct). Bunlar aynı öznitelik sütununda birleştirilmez.",
    ),
)

TABLES: dict[str, TableSchema] = {t.name: t for t in (CELLS, CYCLES, TIMESERIES, RESISTANCE)}
SENTINELS = (-999, -9999, -1e9, 9999, 99999)
SENTINEL_STRINGS = ("unknown", "n/a", "na", "none", "null", "?", "-", "")


# --------------------------------------------------------------------------- doğrulama


class SchemaError(ValueError):
    """Bir tablo şemaya uymadığında yükseltilir; tüm hatalar mesajda listelenir."""


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def extend(self, other: "ValidationReport") -> None:
        self.errors += other.errors
        self.warnings += other.warnings

    def raise_if_failed(self) -> None:
        if self.errors:
            preview = "\n  - ".join(self.errors[:25])
            more = f"\n  … ve {len(self.errors) - 25} hata daha" if len(self.errors) > 25 else ""
            raise SchemaError(f"{len(self.errors)} şema hatası:\n  - {preview}{more}")


_DTYPE_CHECK = {
    "string": lambda s: pd.api.types.is_string_dtype(s) or pd.api.types.is_object_dtype(s),
    "int": lambda s: pd.api.types.is_integer_dtype(s),
    "float": lambda s: pd.api.types.is_float_dtype(s) or pd.api.types.is_integer_dtype(s),
    "bool": lambda s: pd.api.types.is_bool_dtype(s),
    "datetime": lambda s: isinstance(s.dtype, pd.DatetimeTZDtype) and str(s.dtype.tz) == "UTC",
}


def _check_column(df: pd.DataFrame, col: Column, table: str) -> ValidationReport:
    rep = ValidationReport()
    s = df[col.name]
    where = f"{table}.{col.name}"
    nulls = s.isna()
    if col.nullable is False and nulls.any():
        rep.errors.append(f"{where}: {int(nulls.sum())} null değer (bu sütun null olamaz)")
    if nulls.all():
        if col.dtype == "datetime" and not _DTYPE_CHECK["datetime"](s) and len(s):
            rep.errors.append(f"{where}: tip {s.dtype}, beklenen datetime64[ns, UTC]")
        return rep
    if not _DTYPE_CHECK[col.dtype](s):
        rep.errors.append(f"{where}: tip {s.dtype}, beklenen {col.dtype}" + (" (UTC)" if col.dtype == "datetime" else ""))
        return rep
    vals = s[~nulls]
    if col.dtype == "string":
        lowered = vals.astype(str).str.strip().str.lower()
        bad = lowered.isin(SENTINEL_STRINGS)
        if bad.any():
            rep.errors.append(f"{where}: bilinmeyen değer metinle kodlanmış ({sorted(set(vals[bad]))}); null kullanın")
    if col.dtype in ("int", "float"):
        num = vals.astype(float)
        if not np.isfinite(num).all():
            rep.errors.append(f"{where}: sonsuz değer var")
        # süre (s) ve sayaç/sıra sütunları gerçek veride tam 9999 gibi değerler alabilir; sentinel denetimi
        # yalnız ölçülen büyüklüklere uygulanır (gerçek NASA verisinde elapsed_time_s = 9999.0 görüldü)
        countlike = col.unit == "s" or col.name.endswith("_index") or col.name in ("measurement_id",)
        if not countlike and num.isin(SENTINELS).any():
            rep.errors.append(f"{where}: sentinel değer ({sorted(set(num[num.isin(SENTINELS)]))}); null kullanın")
        if col.min is not None and (num < col.min).any():
            rep.errors.append(f"{where}: {int((num < col.min).sum())} değer < {col.min} {col.unit or ''} (birim hatası?)")
        if col.max is not None and (num > col.max).any():
            rep.errors.append(f"{where}: {int((num > col.max).sum())} değer > {col.max} {col.unit or ''} (birim hatası?)")
    if col.allowed is not None:
        bad = ~vals.isin(col.allowed)
        if bad.any():
            rep.errors.append(f"{where}: izin verilmeyen değerler {sorted(map(str, set(vals[bad])))[:5]}; izinli: {list(col.allowed)}")
    return rep


def validate_table(df: pd.DataFrame, schema: TableSchema, current_tolerance_A: float = 0.05) -> ValidationReport:
    rep = ValidationReport()
    missing = [c for c in schema.column_names if c not in df.columns]
    if missing:
        rep.errors.append(f"{schema.name}: eksik sütunlar {missing}")
        return rep
    extra = [c for c in df.columns if c not in schema.column_names]
    if extra:
        rep.warnings.append(f"{schema.name}: şemada olmayan sütunlar yok sayılacak {extra}")
    for col in schema.columns:
        rep.extend(_check_column(df, col, schema.name))

    # Benzersiz anahtar
    dup = df.duplicated(list(schema.primary_key), keep=False)
    if dup.any():
        rep.errors.append(f"{schema.name}: birincil anahtar {schema.primary_key} tekil değil ({int(dup.sum())} satır)")

    # Sıralama ve tablo özel kurallar
    if schema.name == "cycles" and not dup.any():
        rep.extend(_check_cycle_order(df))
    if schema.name == "timeseries" and not dup.any():
        rep.extend(_check_timeseries(df, current_tolerance_A))
    if schema.name == "resistance":
        is_freq = df["method"] == "eis_z_at_freq"
        if df.loc[is_freq, "frequency_Hz"].isna().any():
            rep.errors.append("resistance: eis_z_at_freq satırlarında frequency_Hz zorunlu")
        if df.loc[~is_freq, "frequency_Hz"].notna().any():
            rep.errors.append("resistance: frequency_Hz yalnız eis_z_at_freq satırlarında dolu olabilir")
        if df.loc[df["method"] != "dc_pulse", "pulse_width_s"].notna().any():
            rep.errors.append("resistance: pulse_width_s yalnız dc_pulse satırlarında dolu olabilir")
    return rep


def _check_cycle_order(df: pd.DataFrame) -> ValidationReport:
    rep = ValidationReport()
    for (ds, cell), g in df.groupby(["dataset_id", "cell_id"], sort=False):
        idx = g["cycle_index"].to_numpy()
        if not (np.diff(idx) > 0).all():
            rep.errors.append(f"cycles[{ds}/{cell}]: cycle_index satır sırasında artan değil")
        elif idx[0] != 1 or not (np.diff(idx) == 1).all():
            rep.errors.append(f"cycles[{ds}/{cell}]: cycle_index 1'den başlayıp kesintisiz artmalı")
        for tcol in ("start_time_utc", "test_time_s"):
            t = g[tcol].dropna()
            if len(t) > 1 and (t.diff().dropna() < pd.Timedelta(0) if tcol == "start_time_utc" else t.diff().dropna() < 0).any():
                rep.errors.append(f"cycles[{ds}/{cell}]: {tcol} döngü sırasıyla azalıyor (zaman sıralaması bozuk)")
    return rep


def _check_timeseries(df: pd.DataFrame, tol: float) -> ValidationReport:
    rep = ValidationReport()
    keys = ["dataset_id", "cell_id", "cycle_index"]
    # Satırlar anahtar + sample_index sırasında olmalı
    order = df[keys + ["sample_index"]]
    if not order.equals(order.sort_values(keys + ["sample_index"], kind="stable")):
        rep.errors.append("timeseries: satırlar (dataset_id, cell_id, cycle_index, sample_index) sırasında değil")
        return rep
    g = df.groupby(keys, sort=False)
    dt = g["elapsed_time_s"].diff()
    if (dt < 0).any():
        bad = df.loc[dt < 0, keys].drop_duplicates().head(3).to_dict("records")
        rep.errors.append(f"timeseries: elapsed_time_s döngü içinde azalıyor; örnek: {bad}")
    first = g["sample_index"].transform("first")
    if (first != 0).any():
        rep.errors.append("timeseries: sample_index her döngüde 0'dan başlamalı")
    charge_wrong = (df["step_type"] == "charge") & (df["current_A"] < -tol)
    dis_wrong = (df["step_type"] == "discharge") & (df["current_A"] > tol)
    if charge_wrong.any() or dis_wrong.any():
        rep.errors.append(
            f"timeseries: akım işaret kuralı ihlali (şarj>0, deşarj<0): "
            f"{int(charge_wrong.sum())} şarj, {int(dis_wrong.sum())} deşarj satırı"
        )
    return rep


@dataclass
class CellBundle:
    """Bir adaptörün ürettiği, şemaya uygun tablolar."""

    cells: pd.DataFrame
    cycles: pd.DataFrame
    timeseries: pd.DataFrame | None = None
    resistance: pd.DataFrame | None = None

    def tables(self) -> dict[str, pd.DataFrame]:
        out = {"cells": self.cells, "cycles": self.cycles}
        if self.timeseries is not None:
            out["timeseries"] = self.timeseries
        if self.resistance is not None:
            out["resistance"] = self.resistance
        return out


def validate_bundle(bundle: CellBundle) -> ValidationReport:
    """Tüm tabloları ve tablolar arası referans bütünlüğünü doğrular."""
    rep = ValidationReport()
    for name, df in bundle.tables().items():
        rep.extend(validate_table(df, TABLES[name]))
    if not rep.ok:
        return rep
    cell_keys = set(map(tuple, bundle.cells[["dataset_id", "cell_id"]].to_numpy()))
    cycle_keys = set(map(tuple, bundle.cycles[["dataset_id", "cell_id", "cycle_index"]].to_numpy()))
    orphan_cells = set(map(tuple, bundle.cycles[["dataset_id", "cell_id"]].to_numpy())) - cell_keys
    if orphan_cells:
        rep.errors.append(f"cycles: cells tablosunda olmayan hücreler {sorted(orphan_cells)[:5]}")
    for name in ("timeseries", "resistance"):
        df = bundle.tables().get(name)
        if df is None:
            continue
        orphan = set(map(tuple, df[["dataset_id", "cell_id", "cycle_index"]].drop_duplicates().to_numpy())) - cycle_keys
        if orphan:
            rep.errors.append(f"{name}: cycles tablosunda olmayan döngüler {sorted(orphan)[:5]}")
    no_cycles = cell_keys - {k[:2] for k in cycle_keys}
    if no_cycles:
        rep.warnings.append(f"cells: döngüsü olmayan hücreler {sorted(no_cycles)[:5]}")
    return rep


# --------------------------------------------------------------------------- yardımcılar


def empty_frame(schema: TableSchema) -> pd.DataFrame:
    dtypes = {"string": "object", "int": "int64", "float": "float64", "bool": "bool", "datetime": "datetime64[ns, UTC]"}
    return pd.DataFrame({c.name: pd.Series(dtype=dtypes[c.dtype]) for c in schema.columns})


def conform(df: pd.DataFrame, schema: TableSchema) -> pd.DataFrame:
    """Eksik nullable sütunları null ile ekler, sütunları şema sırasına koyar ve sıralar."""
    out = df.copy()
    for c in schema.columns:
        if c.name not in out.columns:
            if not c.nullable:
                raise SchemaError(f"{schema.name}.{c.name} zorunlu sütun eksik")
            out[c.name] = pd.Series(pd.NaT, index=out.index, dtype="datetime64[ns, UTC]") if c.dtype == "datetime" else np.nan
            if c.dtype == "string":
                out[c.name] = out[c.name].astype(object)
    out = out[schema.column_names]
    for c in schema.columns:  # boş ve dolu tabloların birleşiminde sayısal sütunlar object kalmasın
        if c.dtype in ("float", "int") and out[c.name].dtype == object:
            col = out[c.name]
            num = pd.to_numeric(col, errors="coerce")
            if num.isna().equals(col.isna()):  # yalnız gerçekten sayısal değerler dönüştürülür; metin hata olarak kalır
                out[c.name] = num.astype("float64") if c.dtype == "float" or num.isna().any() else num.astype("int64")
        elif c.dtype == "datetime" and out[c.name].dtype == object and out[c.name].isna().all():
            out[c.name] = pd.Series(pd.NaT, index=out.index, dtype="datetime64[ns, UTC]")
    if schema.order_by:
        out = out.sort_values(list(schema.order_by), kind="stable").reset_index(drop=True)
    return out


def missingness_mask(df: pd.DataFrame, columns: Iterable[str] | None = None) -> pd.DataFrame:
    """``<sütun>__missing`` adlı boolean sütunlardan oluşan eksiklik maskesi.

    Modellerde eksik değer doldurulursa (yalnız eğitim verisine fit edilerek), bu maske
    ayrı öznitelik olarak verilebilir; böylece "bilinmiyor" bilgisi kaybolmaz.
    """
    cols = list(columns) if columns is not None else [c for c in df.columns if df[c].isna().any()]
    return pd.DataFrame({f"{c}__missing": df[c].isna().to_numpy() for c in cols}, index=df.index)


def render_data_dictionary() -> str:
    """Şemadan Markdown veri sözlüğü üretir (docs/data_dictionary.md)."""
    lines = [
        "# Veri Sözlüğü",
        "",
        f"> Bu dosya `src/data/schema.py` içinden üretilir (şema sürümü {SCHEMA_VERSION}). Elle düzenlemeyin:",
        "> `python -m src.data.schema > docs/data_dictionary.md`",
        "",
        "Birim sözleşmesi: kapasite **Ah**, gerilim **V**, akım **A** (şarj +, deşarj −), süre **s**,",
        "sıcaklık **°C** (`degC`), direnç **Ω** (`Ohm`), frekans **Hz**. Bilinmeyen değerler **null** bırakılır;",
        "`-999`, `\"unknown\"` gibi sentinel değerler doğrulayıcı tarafından reddedilir.",
        "",
    ]
    for t in TABLES.values():
        lines += [f"## `{t.name}`", "", t.description, "", f"Birincil anahtar: `{', '.join(t.primary_key)}`", ""]
        lines += ["| Sütun | Tip | Birim | Null | Kısıt | Açıklama |", "|---|---|---|---|---|---|"]
        for c in t.columns:
            cons = []
            if c.allowed:
                cons.append(" / ".join(f"`{a}`" for a in c.allowed))
            if c.min is not None or c.max is not None:
                cons.append(f"[{'' if c.min is None else c.min}, {'' if c.max is None else c.max}]")
            lines.append(
                f"| `{c.name}` | {c.dtype} | {c.unit or ''} | {'evet' if c.nullable else 'hayır'} | {'; '.join(cons)} | {c.description} |"
            )
        if t.notes:
            lines += [""] + [f"- {n}" for n in t.notes]
        lines.append("")
    lines += ["## Kalite bayrakları (`cycles.quality_flag`)", "", "| Bit | Ad | Anlam |", "|---|---|---|"]
    meaning = {
        "MISSING_MEASUREMENT": "Döngüde beklenen bir ölçüm (ör. kapasite) eksik",
        "CAPACITY_OUTLIER": "Kapasite komşu döngülerle tutarsız",
        "PARTIAL_CYCLE": "Tam şarj/deşarj değil (kısmi SOC aralığı, erken kesilme)",
        "DUPLICATE": "Başka bir kaynak kaydının kopyası",
        "NON_AGING": "Kalibrasyon, karakterizasyon veya referans döngüsü",
        "TIME_DISCONTINUITY": "Zaman sıçraması, sıfırlanma veya uzun duraklama",
        "RESUMED": "Testin durdurulup yeniden başlatıldığı ilk döngü",
        "SOURCE_ANNOTATED": "Kaynak tarafından hatalı/şüpheli olarak işaretlenmiş",
    }
    for f in QualityFlag:
        if f.value:
            lines.append(f"| {f.value} | `{f.name}` | {meaning[f.name]} |")
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    print(render_data_dictionary(), end="")
