"""NASA PCoE Battery Aging veri adaptörü (#5).

Kaynak: NASA Ames Prognostics Center of Excellence, "Battery Data Set" (veri seti 5).
Her hücre bir MATLAB dosyasıdır (``B0005.mat`` …). Dosyanın tek üst düzey değişkeni hücre adını
taşır ve ``cycle`` adlı bir yapı dizisi içerir. Dizinin her elemanı bir **işlemdir**:

=====================  =================================================================
Alan                   Anlamı
=====================  =================================================================
``type``               ``charge`` | ``discharge`` | ``impedance``
``ambient_temperature`` Ortam sıcaklığı (°C)
``time``               İşlemin başlangıcı, MATLAB tarih vektörü ``[y, m, d, h, min, s]``
``data``               Ölçümler (aşağıda)
=====================  =================================================================

``data`` alanları: şarj ve deşarjda ``Voltage_measured``, ``Current_measured``,
``Temperature_measured``, ``Time`` (s); deşarjda ek olarak ``Capacity`` (Ah);
empedansta ``Re`` ve ``Rct`` (Ω, EIS eşdeğer devre parametreleri).

Dönüşüm kuralları
-----------------
1. **Kayıt sırası ≠ döngü kimliği.** Ortak şemadaki ``cycle_index`` yalnız deşarj kayıtlarını sayar.
   Bir deşarj, kendisinden önceki ve henüz eşleşmemiş en son şarj kaydıyla bir fiziksel döngü
   oluşturur. Kaynaktaki kayıt numaraları ``source_cycle_id`` içinde saklanır (ör. ``rec3+rec4``).
2. **Empedans geleceğe taşınmaz.** Bir empedans ölçümü, ondan *önce* tamamlanmış en son deşarj
   döngüsüne bağlanır. İlk deşarjdan önce yapılan ölçümler bağlanacak döngü olmadığı için atılır
   ve raporlanır.
3. **Kör düzeltme yapılmaz.** Geçersiz kapasite null olur; aykırı değerler, kapasite toparlanmaları,
   tekrarlı/geri giden zaman damgaları ve uzun duraklamalar ``quality_flag`` ve :class:`NasaQC`
   raporuyla işaretlenir. Kapasite eğrisi monotonlaştırılmaz.
4. **Zaman dilimi uydurulmaz.** MATLAB tarih vektörü saat dilimi içermez; bu yüzden
   ``start_time_utc`` / ``measured_at_utc`` null bırakılır, süreler ``test_time_s`` ile verilir.

Kapsam
------
Varsayılan kapsam, koşulları NASA README dosyasında açıkça tanımlanan B0005, B0006, B0007 ve
B0018 hücreleridir (:data:`VERIFIED_CELLS`). Diğer hücreler ``allow_unverified=True`` ile okunabilir;
protokolleri veriden çıkarılır ve ``notes`` alanında "doğrulanmadı" olarak işaretlenir.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.data.adapters.base import BaseAdapter
from src.data.schema import CellBundle, QualityFlag

NOMINAL_CAPACITY_AH = 2.0  # README: 2 Ah nominal (EOL: %30 kayıp, 2 → 1,4 Ah)
CURRENT_TOL_A = 0.05  # şema doğrulayıcısıyla aynı tolerans
OUTLIER_FRAC = 0.10  # yerel medyandan sapma > %10 nominal (0,2 Ah) → CAPACITY_OUTLIER
RECOVERY_FRAC = 0.01  # önceki geçerli kapasiteden artış > %1 nominal (0,02 Ah) → toparlanma (rapor)
LONG_PAUSE_S = 24 * 3600  # ardışık deşarjlar arası > 24 saat → TIME_DISCONTINUITY

ARCHIVE_FY08Q4 = "nasa_arc_fy08q4"


@dataclass(frozen=True)
class CellInfo:
    """README'de tanımlı deney koşulları (yalnız doğrulanmış alt küme)."""

    ambient_C: float
    discharge: str
    cutoff_V: float
    archive: str


# NASA README (BatteryAgingARC-FY08Q4): oda sıcaklığı (24 °C); şarj 1,5 A CC → 4,2 V, CV → 20 mA;
# deşarj 2 A CC; kesme gerilimleri hücreye göre farklı; empedans EIS 0,1 Hz – 5 kHz.
VERIFIED_CELLS: dict[str, CellInfo] = {
    "B0005": CellInfo(24.0, "cc_2A", 2.7, ARCHIVE_FY08Q4),
    "B0006": CellInfo(24.0, "cc_2A", 2.5, ARCHIVE_FY08Q4),
    "B0007": CellInfo(24.0, "cc_2A", 2.2, ARCHIVE_FY08Q4),
    "B0018": CellInfo(24.0, "cc_2A", 2.5, ARCHIVE_FY08Q4),
}
CHARGE_PROTOCOL = "cc_1.5A_to_4.2V_cv_to_20mA"

REQUIRED_FIELDS = {
    "charge": ("Voltage_measured", "Current_measured", "Temperature_measured", "Time"),
    "discharge": ("Voltage_measured", "Current_measured", "Temperature_measured", "Time", "Capacity"),
    "impedance": ("Re", "Rct"),
}


class NasaFormatError(ValueError):
    """Dosya beklenen NASA yapısında değil. Mesaj dosya adını ve eksik parçayı söyler."""


# --------------------------------------------------------------------------- ham kayıtlar


@dataclass
class RawRecord:
    raw_index: int  # kaynaktaki 1 tabanlı kayıt sırası
    type: str
    ambient_C: float | None
    start: datetime | None
    data: dict[str, Any]
    missing_fields: tuple[str, ...] = ()


def _datevec(v) -> datetime | None:
    arr = np.atleast_1d(np.asarray(v, dtype=float)).ravel()
    if arr.size != 6 or not np.isfinite(arr).all():
        return None
    y, mo, d, h, mi, s = arr
    try:
        return datetime(int(y), int(mo), int(d), int(h), int(mi)) + timedelta(seconds=float(s))
    except ValueError:
        return None


def _as_array(v) -> np.ndarray:
    a = np.asarray(v)
    if np.iscomplexobj(a):
        return a  # karmaşık değerler çağıranda ele alınır
    return np.atleast_1d(a.astype(float)).ravel()


def read_mat(path: str | Path) -> list[RawRecord]:
    """MAT dosyasını kayıt listesine çevirir. Yapı bozuksa :class:`NasaFormatError`."""
    from scipy.io import loadmat  # scipy yalnız bu adaptörde gerekir

    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"NASA dosyası bulunamadı: {path} (önce `python -m src.data.acquire download extract --dataset nasa`)")
    try:
        m = loadmat(path, squeeze_me=True, struct_as_record=False)
    except Exception as e:  # scipy farklı hata türleri yükseltebilir
        raise NasaFormatError(f"{path.name}: MATLAB dosyası olarak okunamadı ({type(e).__name__}: {e})") from None
    keys = [k for k in m if not k.startswith("__")]
    name = path.stem if path.stem in m else (keys[0] if len(keys) == 1 else None)
    if name is None:
        raise NasaFormatError(f"{path.name}: hücre değişkeni bulunamadı; dosyadaki değişkenler {keys}")
    top = m[name]
    if not hasattr(top, "cycle"):
        raise NasaFormatError(f"{path.name}: '{name}' yapısında 'cycle' alanı yok")
    recs: list[RawRecord] = []
    for i, c in enumerate(np.atleast_1d(top.cycle), start=1):
        for attr in ("type", "data"):
            if not hasattr(c, attr):
                raise NasaFormatError(f"{path.name}: kayıt {i} '{attr}' alanı içermiyor")
        typ = str(c.type).strip().lower()
        fields_ = tuple(getattr(c.data, "_fieldnames", ()) or ())
        data = {f: getattr(c.data, f) for f in fields_}
        missing = tuple(f for f in REQUIRED_FIELDS.get(typ, ()) if f not in data)
        amb = getattr(c, "ambient_temperature", None)
        amb_f = float(amb) if amb is not None and np.size(amb) == 1 and np.isfinite(float(amb)) else None
        recs.append(RawRecord(i, typ, amb_f, _datevec(getattr(c, "time", None)), data, missing))
    return recs


# --------------------------------------------------------------------------- kalite raporu


@dataclass
class NasaQC:
    """Bir hücrenin dönüşüm raporu. Hiçbir sorun sessizce düzeltilmez; hepsi burada sayılır."""

    cell_id: str
    file_sha256: str = ""
    records_by_type: dict[str, int] = field(default_factory=dict)
    cycles: int = 0
    unpaired_charges: list[int] = field(default_factory=list)  # ardışık şarjlarda eşleşmeyen kayıt no
    unknown_records: list[int] = field(default_factory=list)
    impedance_dropped: list[int] = field(default_factory=list)  # ilk deşarjdan önce
    impedance_invalid: list[int] = field(default_factory=list)  # Re/Rct geçersiz
    missing_fields: dict[int, tuple[str, ...]] = field(default_factory=dict)
    invalid_capacity: list[int] = field(default_factory=list)  # cycle_index
    capacity_outliers: list[int] = field(default_factory=list)
    recoveries: list[dict] = field(default_factory=list)  # {cycle_index, delta_Ah, pause_h}
    long_pauses: list[int] = field(default_factory=list)
    time_not_monotonic: list[int] = field(default_factory=list)  # kayıt içi geri giden zaman
    repeated_timestamps: int = 0
    samples_dropped: int = 0  # NaN / aralık dışı örnek
    timeseries_excluded: list[int] = field(default_factory=list)
    sign_flipped: bool = False
    min_discharge_voltage_V: float | None = None
    cutoff_V: float | None = None
    verified: bool = False

    def summary_row(self, cycles: pd.DataFrame) -> dict:
        cap = cycles["discharge_capacity_Ah"].dropna()
        return {
            "cell_id": self.cell_id,
            "verified_scope": self.verified,
            "records": sum(self.records_by_type.values()),
            **{f"records_{k}": v for k, v in sorted(self.records_by_type.items())},
            "cycles": self.cycles,
            "capacity_first_Ah": round(float(cap.iloc[0]), 4) if len(cap) else None,
            "capacity_last_Ah": round(float(cap.iloc[-1]), 4) if len(cap) else None,
            "capacity_min_Ah": round(float(cap.min()), 4) if len(cap) else None,
            "invalid_capacity": len(self.invalid_capacity),
            "capacity_outliers": len(self.capacity_outliers),
            "recoveries": len(self.recoveries),
            "long_pauses": len(self.long_pauses),
            "unpaired_charges": len(self.unpaired_charges),
            "impedance_dropped": len(self.impedance_dropped),
            "impedance_invalid": len(self.impedance_invalid),
            "records_missing_fields": len(self.missing_fields),
            "time_not_monotonic": len(self.time_not_monotonic),
            "repeated_timestamps": self.repeated_timestamps,
            "samples_dropped": self.samples_dropped,
            "cutoff_V_readme": self.cutoff_V,
            "min_discharge_voltage_V": self.min_discharge_voltage_V,
        }


# --------------------------------------------------------------------------- dönüşüm


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _samples(rec: RawRecord, qc: NasaQC) -> pd.DataFrame | None:
    """Kayıttaki örnekleri tabloya çevirir; NaN/aralık dışı örnekleri sayarak çıkarır."""
    d = rec.data
    if any(f not in d for f in ("Time", "Voltage_measured", "Current_measured")):
        return None
    t, v, i = (_as_array(d[f]) for f in ("Time", "Voltage_measured", "Current_measured"))
    temp = _as_array(d["Temperature_measured"]) if "Temperature_measured" in d else np.full(t.shape, np.nan)
    n = min(len(t), len(v), len(i), len(temp))
    if len({len(t), len(v), len(i), len(temp)}) > 1:
        qc.samples_dropped += max(len(t), len(v), len(i), len(temp)) - n
    df = pd.DataFrame({"t": t[:n], "V": v[:n], "I": i[:n], "T": temp[:n].astype(float)})
    ok = np.isfinite(df[["t", "V", "I"]]).all(axis=1) & df["V"].between(0, 5)
    qc.samples_dropped += int((~ok).sum())
    df = df[ok].reset_index(drop=True)
    df.loc[~df["T"].between(-40, 100), "T"] = np.nan
    if len(df) > 1:
        dt = np.diff(df["t"].to_numpy())
        qc.repeated_timestamps += int((dt == 0).sum())
        if (dt < 0).any():
            qc.time_not_monotonic.append(rec.raw_index)
            df.attrs["time_not_monotonic"] = True
    return df


def _charge_capacity(df: pd.DataFrame | None) -> float | None:
    if df is None or len(df) < 2 or df.attrs.get("time_not_monotonic"):
        return None
    i = df["I"].clip(lower=0).to_numpy()
    return float(np.trapezoid(i, df["t"].to_numpy()) / 3600.0)


def _impedance_value(v) -> float | None:
    a = np.asarray(v)
    if a.size != 1:
        return None
    x = complex(a.item())
    if abs(x.imag) > 1e-9 * max(1.0, abs(x.real)):
        return None
    x = x.real
    return x if np.isfinite(x) and 0 < x < 10 else None


class NasaAdapter(BaseAdapter):
    """NASA ``.mat`` dosyalarını ortak şemaya çevirir.

    ``data_root`` altında ``nasa/cells/<HÜCRE>.mat`` beklenir (``src.data.acquire extract`` düzeni).
    ``verify_checksums=True`` iken dosyanın SHA-256'sı ``data_manifest.csv`` ile karşılaştırılır.
    """

    dataset_id = "nasa"

    def __init__(
        self,
        data_root: str | Path | None = None,
        cells: list[str] | tuple[str, ...] | None = None,
        allow_unverified: bool = False,
        verify_checksums: bool = True,
        manifest: str | Path | None = None,
        allow_partial: bool = False,
    ):
        from src.data.acquire import DEFAULT_DATA_ROOT, DEFAULT_MANIFEST, read_manifest

        super().__init__(data_root if data_root is not None else DEFAULT_DATA_ROOT)
        self.cells = list(cells) if cells else list(VERIFIED_CELLS)
        unverified = [c for c in self.cells if c not in VERIFIED_CELLS]
        if unverified and not allow_unverified:
            raise ValueError(
                f"{unverified} doğrulanmış kapsam dışında (kapsam: {list(VERIFIED_CELLS)}). "
                "Bu hücreler için allow_unverified=True verin; protokolleri veriden çıkarılır."
            )
        self.verify_checksums = verify_checksums
        self.allow_partial = allow_partial  # True: okunamayan hücre gerekçesiyle dışlanır (analiz akışı)
        self._manifest = {e.file_id: e for e in read_manifest(manifest or DEFAULT_MANIFEST) if e.dataset == "nasa"}
        self.qc: dict[str, NasaQC] = {}

    def path_of(self, cell: str) -> Path:
        return self.data_root / "nasa" / "cells" / f"{cell}.mat"

    # ---------------------------------------------------------------- tek hücre

    def convert_cell(self, cell: str, include_timeseries: bool) -> tuple[dict, pd.DataFrame, pd.DataFrame, pd.DataFrame | None, NasaQC]:
        path = self.path_of(cell)
        qc = NasaQC(cell_id=cell, verified=cell in VERIFIED_CELLS)
        if path.exists():
            qc.file_sha256 = _sha256(path)
            entry = self._manifest.get(f"nasa_{cell}")
            if self.verify_checksums and entry is not None and entry.sha256 and entry.sha256 != qc.file_sha256:
                raise NasaFormatError(
                    f"{path.name}: SHA-256 manifestle uyuşmuyor (beklenen {entry.sha256[:12]}…, bulunan {qc.file_sha256[:12]}…). "
                    "Dosya bozuk ya da farklı bir sürüm."
                )
        records = read_mat(path)
        for r in records:
            qc.records_by_type[r.type] = qc.records_by_type.get(r.type, 0) + 1
            if r.missing_fields:
                qc.missing_fields[r.raw_index] = r.missing_fields

        # 1) Kayıtları fiziksel döngülere eşle
        pairs: list[tuple[RawRecord | None, RawRecord]] = []
        impedance: list[tuple[int, RawRecord]] = []
        pending: RawRecord | None = None
        for r in records:
            if r.type == "charge":
                if pending is not None:
                    qc.unpaired_charges.append(pending.raw_index)
                pending = r
            elif r.type == "discharge":
                pairs.append((pending, r))
                pending = None
            elif r.type == "impedance":
                if not pairs:
                    qc.impedance_dropped.append(r.raw_index)
                else:
                    impedance.append((len(pairs), r))
            else:
                qc.unknown_records.append(r.raw_index)
        if pending is not None:
            qc.unpaired_charges.append(pending.raw_index)
        if not pairs:
            raise NasaFormatError(f"{path.name}: hiç deşarj kaydı yok; kapasite etiketi üretilemez")
        qc.cycles = len(pairs)

        # 2) Akım işareti: deşarj akımı negatif olmalı (kaynak sözleşmesi); değilse tüm hücre çevrilir
        meds = []
        for _, d in pairs:
            if "Current_measured" in d.data:
                a = _as_array(d.data["Current_measured"])
                a = a[np.isfinite(a)] if not np.iscomplexobj(a) else a.real
                if a.size:
                    meds.append(float(np.median(a)))
        sign = -1.0 if meds and np.median(meds) > CURRENT_TOL_A else 1.0
        qc.sign_flipped = sign < 0

        t0 = next((r.start for r in records if r.start is not None), None)
        rel = lambda dt: (dt - t0).total_seconds() if (dt is not None and t0 is not None) else np.nan  # noqa: E731

        rows, ts_parts, min_v = [], [], []
        for k, (ch, dis) in enumerate(pairs, start=1):
            flag = QualityFlag.OK
            dis_df = _samples(dis, qc)
            ch_df = _samples(ch, qc) if ch is not None else None
            for df_ in (dis_df, ch_df):
                if df_ is not None:
                    df_["I"] *= sign
            cap = dis.data.get("Capacity")
            cap_v = float(np.asarray(cap).ravel()[0]) if cap is not None and np.size(cap) >= 1 and not np.iscomplexobj(cap) else np.nan
            if not (np.isfinite(cap_v) and 0 < cap_v <= 500):
                qc.invalid_capacity.append(k)
                cap_v = np.nan
                flag |= QualityFlag.MISSING_MEASUREMENT
            if dis.missing_fields or (ch is not None and ch.missing_fields) or dis_df is None or len(dis_df) == 0:
                flag |= QualityFlag.MISSING_MEASUREMENT
            bad_time = any(df_ is not None and df_.attrs.get("time_not_monotonic") for df_ in (dis_df, ch_df))
            if bad_time:
                flag |= QualityFlag.TIME_DISCONTINUITY

            dis_I = dis_df["I"] if dis_df is not None and len(dis_df) else pd.Series(dtype=float)
            dis_I_neg = dis_I[dis_I < -CURRENT_TOL_A]
            temps = pd.concat([x["T"] for x in (ch_df, dis_df) if x is not None and len(x)], ignore_index=True) if (ch_df is not None or dis_df is not None) else pd.Series(dtype=float)
            if dis_df is not None and len(dis_df):
                min_v.append(float(dis_df["V"].min()))
            start = ch.start if ch is not None and ch.start is not None else dis.start
            rows.append(
                {
                    "dataset_id": "nasa",
                    "cell_id": cell,
                    "cycle_index": k,
                    "source_cycle_id": (f"rec{ch.raw_index}+" if ch is not None else "") + f"rec{dis.raw_index}",
                    "cycle_type": "cycle" if ch is not None else "discharge",
                    "start_time_utc": pd.NaT,
                    "test_time_s": rel(start),
                    "_dis_start_s": rel(dis.start),
                    "charge_capacity_Ah": _charge_capacity(ch_df),
                    "discharge_capacity_Ah": cap_v,
                    "charge_time_s": float(ch_df["t"].iloc[-1] - ch_df["t"].iloc[0]) if ch_df is not None and len(ch_df) > 1 and not ch_df.attrs.get("time_not_monotonic") else np.nan,
                    "discharge_time_s": float(dis_df["t"].iloc[-1] - dis_df["t"].iloc[0]) if dis_df is not None and len(dis_df) > 1 and not dis_df.attrs.get("time_not_monotonic") else np.nan,
                    "discharge_current_A": float(dis_I_neg.median()) if len(dis_I_neg) else np.nan,
                    "temperature_mean_C": float(temps.mean()) if temps.notna().any() else np.nan,
                    "temperature_max_C": float(temps.max()) if temps.notna().any() else np.nan,
                    "ambient_temperature_C": dis.ambient_C if dis.ambient_C is not None else np.nan,
                    "quality_flag": int(flag),
                }
            )
            if include_timeseries:
                part = self._cycle_timeseries(cell, k, ch, ch_df, dis, dis_df, qc)
                if part is not None:
                    ts_parts.append(part)
        qc.min_discharge_voltage_V = round(min(min_v), 4) if min_v else None

        cycles = pd.DataFrame(rows)
        self._time_checks(cycles, qc)
        self._capacity_checks(cycles, qc)
        cycles = cycles.drop(columns=["_dis_start_s"])
        cycles["start_time_utc"] = pd.Series(pd.NaT, index=cycles.index, dtype="datetime64[ns, UTC]")

        res = self._resistance(cell, impedance, qc)
        info = VERIFIED_CELLS.get(cell)
        qc.cutoff_V = info.cutoff_V if info else None
        med_I = cycles["discharge_current_A"].median()
        amb = cycles["ambient_temperature_C"].dropna()
        entry = self._manifest.get(f"nasa_{cell}")
        cell_row = {
            "dataset_id": "nasa",
            "cell_id": cell,
            "chemistry": None,  # README katot kimyasını belirtmez; tahmin edilmez
            "nominal_capacity_Ah": NOMINAL_CAPACITY_AH,
            "form_factor": "cylindrical_18650",
            "manufacturer_model": None,
            "batch_id": info.archive if info else (entry.parent if entry else None),
            "protocol": (
                f"discharge_{info.discharge}_to_{info.cutoff_V}V;charge_{CHARGE_PROTOCOL}"
                if info
                else f"inferred:discharge_{abs(med_I):.1f}A_min_{qc.min_discharge_voltage_V}V"
            ),
            "ambient_temperature_C": info.ambient_C if info else (float(amb.median()) if amb.nunique() == 1 else np.nan),
            "source_files": f"nasa_{cell}",
            "notes": (
                "Koşullar NASA README'den (doğrulanmış kapsam #5)."
                if info
                else "Doğrulanmamış kapsam: protokol veriden çıkarıldı, README ile karşılaştırılmadı."
            ),
        }
        ts = pd.concat(ts_parts, ignore_index=True) if include_timeseries and ts_parts else (None if not include_timeseries else _empty_ts())
        return cell_row, cycles, res, ts, qc

    def _cycle_timeseries(self, cell, k, ch, ch_df, dis, dis_df, qc) -> pd.DataFrame | None:
        """Şarj ve deşarj örneklerini döngü başından geçen süreye yerleştirir.

        Deşarjın şarja göre konumu iki kaydın başlangıç zamanı farkından gelir. Bu fark bilinmiyorsa
        veya şarj bitmeden deşarj başlamış görünüyorsa aradaki süre uydurulmaz; döngünün örnekleri
        dışarıda bırakılır ve raporlanır.
        """
        if any(x is not None and x.attrs.get("time_not_monotonic") for x in (ch_df, dis_df)):
            qc.timeseries_excluded.append(k)
            return None
        has_ch = ch_df is not None and len(ch_df) > 0
        has_dis = dis_df is not None and len(dis_df) > 0
        parts = []
        if has_ch:
            parts.append(ch_df.assign(elapsed=ch_df["t"] - ch_df["t"].iloc[0]))
        if has_dis:
            d_el = dis_df["t"] - dis_df["t"].iloc[0]
            if has_ch:
                if ch.start is None or dis.start is None:
                    qc.timeseries_excluded.append(k)
                    return None
                gap = (dis.start - ch.start).total_seconds() + float(dis_df["t"].iloc[0] - ch_df["t"].iloc[0])
                if gap < float(parts[0]["elapsed"].iloc[-1]) - 1.0:
                    qc.timeseries_excluded.append(k)
                    return None
                d_el = d_el + max(gap, float(parts[0]["elapsed"].iloc[-1]))
            parts.append(dis_df.assign(elapsed=d_el))
        if not parts:
            return None
        df = pd.concat(parts, ignore_index=True)
        step = np.where(df["I"] > CURRENT_TOL_A, "charge", np.where(df["I"] < -CURRENT_TOL_A, "discharge", "rest"))
        return pd.DataFrame(
            {
                "dataset_id": "nasa",
                "cell_id": cell,
                "cycle_index": k,
                "sample_index": np.arange(len(df), dtype="int64"),
                "elapsed_time_s": df["elapsed"].to_numpy(dtype=float),
                "voltage_V": df["V"].to_numpy(dtype=float),
                "current_A": df["I"].to_numpy(dtype=float),
                "temperature_C": df["T"].to_numpy(dtype=float),
                "step_type": step,
                "charge_capacity_Ah": np.nan,
                "discharge_capacity_Ah": np.nan,
            }
        )

    @staticmethod
    def _time_checks(cycles: pd.DataFrame, qc: NasaQC) -> None:
        # test_time_s geri giderse (saat sıfırlanması) değer null olur ve döngü işaretlenir
        t = cycles["test_time_s"].to_numpy(dtype=float)
        running = -np.inf
        for j, x in enumerate(t):
            if np.isnan(x):
                continue
            if x < running:
                cycles.loc[j, "test_time_s"] = np.nan
                cycles.loc[j, "quality_flag"] |= int(QualityFlag.TIME_DISCONTINUITY)
            else:
                running = x
        d = cycles["_dis_start_s"].to_numpy(dtype=float)
        for j in range(1, len(d)):
            if np.isfinite(d[j]) and np.isfinite(d[j - 1]) and d[j] - d[j - 1] > LONG_PAUSE_S:
                qc.long_pauses.append(int(cycles.loc[j, "cycle_index"]))
                cycles.loc[j, "quality_flag"] |= int(QualityFlag.TIME_DISCONTINUITY)

    @staticmethod
    def _capacity_checks(cycles: pd.DataFrame, qc: NasaQC) -> None:
        cap = cycles["discharge_capacity_Ah"]
        med = cap.rolling(5, center=True, min_periods=3).median()
        out = (cap - med).abs() > OUTLIER_FRAC * NOMINAL_CAPACITY_AH
        for j in np.flatnonzero(out.to_numpy()):
            qc.capacity_outliers.append(int(cycles.loc[j, "cycle_index"]))
            cycles.loc[j, "quality_flag"] |= int(QualityFlag.CAPACITY_OUTLIER)
        prev, prev_t = None, None
        for j in range(len(cycles)):
            c, t = cap.iloc[j], cycles["_dis_start_s"].iloc[j]
            if not np.isfinite(c):
                continue
            if prev is not None and c - prev > RECOVERY_FRAC * NOMINAL_CAPACITY_AH:
                pause = (t - prev_t) / 3600 if np.isfinite(t) and np.isfinite(prev_t) else None
                qc.recoveries.append({"cycle_index": int(cycles["cycle_index"].iloc[j]), "delta_Ah": round(float(c - prev), 4), "pause_h": None if pause is None else round(pause, 2)})
            prev, prev_t = c, t

    @staticmethod
    def _resistance(cell: str, impedance: list[tuple[int, RawRecord]], qc: NasaQC) -> pd.DataFrame:
        rows, counter = [], {}
        for k, r in impedance:
            vals = {m: _impedance_value(r.data[f]) if f in r.data else None for m, f in (("eis_re", "Re"), ("eis_rct", "Rct"))}
            if any(v is None for v in vals.values()):
                qc.impedance_invalid.append(r.raw_index)
            for method, v in vals.items():
                if v is None:
                    continue
                mid = counter.get((k, method), 0)
                counter[(k, method)] = mid + 1
                rows.append({"dataset_id": "nasa", "cell_id": cell, "cycle_index": k, "measurement_id": mid, "method": method,
                             "value_Ohm": v, "frequency_Hz": np.nan, "soc_pct": np.nan, "pulse_width_s": np.nan, "measured_at_utc": pd.NaT})
        df = pd.DataFrame(rows, columns=["dataset_id", "cell_id", "cycle_index", "measurement_id", "method", "value_Ohm",
                                         "frequency_Hz", "soc_pct", "pulse_width_s", "measured_at_utc"])
        df["measured_at_utc"] = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns, UTC]")
        return df.astype({"cycle_index": "int64", "measurement_id": "int64"})

    # ---------------------------------------------------------------- tüm hücreler

    def _read(self, include_timeseries: bool) -> CellBundle:
        cells, cycles, res, ts = [], [], [], []
        self.excluded_cells: dict[str, str] = {}
        for cell in self.cells:
            try:
                c, cy, r, t, qc = self.convert_cell(cell, include_timeseries)
            except (NasaFormatError, KeyError, ValueError) as e:  # tek hücre veri setinin geri kalanını durdurmaz
                if not self.allow_partial:
                    raise
                self.excluded_cells[cell] = f"{type(e).__name__}: {str(e)[:300]}"
                continue
            cells.append(c)
            cycles.append(cy)
            res.append(r)
            if t is not None:
                ts.append(t)
            self.qc[cell] = qc
        if not cells:
            raise NasaFormatError(f"hiçbir NASA hücresi okunamadı: {self.excluded_cells}")
        return CellBundle(
            cells=pd.DataFrame(cells),
            cycles=pd.concat(cycles, ignore_index=True),
            resistance=pd.concat(res, ignore_index=True),
            timeseries=pd.concat(ts, ignore_index=True) if include_timeseries else None,
        )


def _empty_ts() -> pd.DataFrame:
    from src.data.schema import TIMESERIES, empty_frame

    return empty_frame(TIMESERIES)


# --------------------------------------------------------------------------- rapor


def _md(df: pd.DataFrame) -> str:
    """Bağımlılık eklemeden basit Markdown tablosu."""
    fmt = lambda v: "" if v is None or (isinstance(v, float) and np.isnan(v)) else (f"{v:.4g}" if isinstance(v, float) else str(v))  # noqa: E731
    head = "| " + " | ".join(map(str, df.columns)) + " |"
    sep = "|" + "|".join("---" for _ in df.columns) + "|"
    body = ["| " + " | ".join(fmt(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join([head, sep, *body])


def raw_vs_output(adapter: NasaAdapter, cell: str, bundle: CellBundle, n_head: int = 3) -> pd.DataFrame:
    """Ham deşarj kayıtları ile ortak şema çıktısını yan yana koyar (kabul kriteri: ≥2 hücre belgeli)."""
    records = read_mat(adapter.path_of(cell))
    dis = [r for r in records if r.type == "discharge"]
    cyc = bundle.cycles[bundle.cycles["cell_id"] == cell].reset_index(drop=True)
    ts = bundle.timeseries
    pick = sorted(set(list(range(min(n_head, len(dis)))) + [len(dis) // 2, len(dis) - 1]))
    rows = []
    for j in pick:
        r, out = dis[j], cyc.iloc[j]
        raw_cap = r.data.get("Capacity")
        rows.append({
            "cycle_index": int(out["cycle_index"]),
            "source_cycle_id": out["source_cycle_id"],
            "raw_record": r.raw_index,
            "raw_Capacity_Ah": float(np.asarray(raw_cap).ravel()[0]) if raw_cap is not None else None,
            "out_discharge_capacity_Ah": out["discharge_capacity_Ah"],
            "raw_discharge_samples": int(np.size(r.data.get("Time", []))),
            "out_timeseries_rows": int(((ts["cell_id"] == cell) & (ts["cycle_index"] == out["cycle_index"])).sum()) if ts is not None else None,
            "raw_min_V": float(np.nanmin(_as_array(r.data["Voltage_measured"]))) if "Voltage_measured" in r.data else None,
            "out_discharge_current_A": out["discharge_current_A"],
            "quality_flag": int(out["quality_flag"]),
        })
    return pd.DataFrame(rows)


def write_report(adapter: NasaAdapter, bundle: CellBundle, out_dir: Path, compare_cells: list[str]) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = pd.DataFrame([adapter.qc[c].summary_row(bundle.cycles[bundle.cycles["cell_id"] == c]) for c in adapter.cells])
    summary.to_csv(out_dir / "nasa_summary.csv", index=False)
    bundle.cycles[["cell_id", "cycle_index", "source_cycle_id", "discharge_capacity_Ah", "quality_flag"]].to_csv(out_dir / "nasa_capacity.csv", index=False)
    lines = ["# NASA adaptörü kalite raporu", "", f"Adaptör: `src/data/adapters/nasa.py` · hücreler: {', '.join(adapter.cells)}", ""]
    lines += ["## Hücre özeti", "", _md(summary), ""]
    for c in adapter.cells:
        q = adapter.qc[c]
        lines += [f"## {c}", "", f"- Dosya SHA-256: `{q.file_sha256}`",
                  f"- Kayıt türleri: {q.records_by_type}; fiziksel döngü: {q.cycles}",
                  f"- README kesme gerilimi: {q.cutoff_V} V; gözlenen en düşük deşarj gerilimi: {q.min_discharge_voltage_V} V",
                  f"- Eşleşmeyen şarj kayıtları: {q.unpaired_charges or 'yok'}; ilk deşarjdan önceki empedans (atıldı): {q.impedance_dropped or 'yok'}",
                  f"- Geçersiz kapasite (döngü): {q.invalid_capacity or 'yok'}; aykırı kapasite: {q.capacity_outliers or 'yok'}",
                  f"- Kapasite toparlanmaları (düzeltilmedi): {q.recoveries or 'yok'}",
                  f"- Uzun duraklamalar (>24 sa): {q.long_pauses or 'yok'}; kayıt içi geri giden zaman: {q.time_not_monotonic or 'yok'}",
                  f"- Tekrarlı zaman damgası: {q.repeated_timestamps}; çıkarılan örnek (NaN/aralık dışı): {q.samples_dropped}",
                  f"- Eksik alanlı kayıtlar: {q.missing_fields or 'yok'}", ""]
    for c in compare_cells:
        lines += [f"## Ham kayıt – çıktı karşılaştırması: {c}", "", _md(raw_vs_output(adapter, c, bundle)), ""]
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(7, 4))
        for c in adapter.cells:
            g = bundle.cycles[bundle.cycles["cell_id"] == c]
            ax.plot(g["cycle_index"], g["discharge_capacity_Ah"], label=c, lw=1.4)
        ax.axhline(0.7 * NOMINAL_CAPACITY_AH, ls="--", c="gray", lw=1)
        ax.set_xlabel("Döngü (cycle_index)")
        ax.set_ylabel("Deşarj kapasitesi (Ah)")
        ax.legend()
        fig.tight_layout()
        fig.savefig(out_dir / "nasa_capacity.png", dpi=150)
        lines += ["![Kapasite eğrileri](nasa_capacity.png)", ""]
    except ImportError:
        lines += ["_matplotlib kurulu olmadığı için grafik üretilmedi; eğri verisi nasa_capacity.csv içinde._", ""]
    path = out_dir / "nasa_qc.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m src.data.adapters.nasa", description="NASA verisini ortak şemaya çevir ve kalite raporu üret")
    p.add_argument("command", choices=["report", "convert"])
    p.add_argument("--data-root", default=None)
    p.add_argument("--cells", nargs="*", default=None)
    p.add_argument("--allow-unverified", action="store_true")
    p.add_argument("--compare", nargs="*", default=["B0005", "B0006"], help="ham–çıktı karşılaştırması yapılacak hücreler (en az 2)")
    p.add_argument("--out", default="reports/data/nasa")
    p.add_argument("--no-verify", action="store_true", help="SHA-256 manifest kontrolünü atla (yalnız hata ayıklama)")
    a = p.parse_args(argv)
    ad = NasaAdapter(a.data_root, a.cells, allow_unverified=a.allow_unverified, verify_checksums=not a.no_verify,
                     allow_partial=a.allow_unverified)
    bundle = ad.load(include_timeseries=True)
    out = Path(a.out)
    if a.command == "convert":
        out.mkdir(parents=True, exist_ok=True)
        for name, df in bundle.tables().items():
            df.to_csv(out / f"{name}.csv", index=False)
        print(f"Tablolar yazıldı: {out}")
    else:
        compare = [c for c in a.compare if c in ad.cells]
        print(f"Rapor: {write_report(ad, bundle, out, compare)}")
    for w in ad.report.warnings:
        print("UYARI:", w, file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
