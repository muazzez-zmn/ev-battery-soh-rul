"""MIT-Stanford-TRI (Severson ve ark., 2019) veri adaptörü (#7).

Kaynak: data.matr.io'daki üç "batchdata_updated_struct_errorcorrect" MATLAB 7.3 (HDF5) dosyası.
Her dosyada ``batch`` yapısı hücre başına şu alanları taşır (nesne referansları üzerinden):

- **descriptors:** ``policy_readable`` (şarj politikası), ``cycle_life``, ``barcode``, ``channel_id``
- **summary** (döngü başına): ``cycle``, ``QDischarge``, ``QCharge``, ``IR``, ``Tmax``, ``Tavg``, ``Tmin``,
  ``chargetime``
- **cycles** (döngü içi): ``t``, ``I``, ``V``, ``T``, ``Qc``, ``Qd`` ve türetilmiş ``Qdlin``, ``Tdlin``,
  ``discharge_dQdV``

Okuma iki katmanlıdır:

1. :func:`read_batch` HDF5 dosyasını düz Python yapılarına (:class:`RawCell`) çevirir. ``h5py`` yalnız
   burada gerekir.
2. :func:`build` kimlik doğrulama, birleştirme, dışlama ve ortak şemaya dönüşümü yapar. Saf
   numpy/pandas'tır ve gerçek dosya olmadan test edilir.

Yazar ön işlemesi (Load Data.ipynb, veri işleme kodu) bu dosyaya **kopyalanmadı**; adımları
belgelenip bağımsız olarak uygulandı. Ayrıntı ve farklar: ``docs/adapters/severson.md``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.data.adapters.base import BaseAdapter
from src.data.schema import RESISTANCE, TIMESERIES, CellBundle, QualityFlag, empty_frame

NOMINAL_CAPACITY_AH = 1.1
AMBIENT_C = 30.0
EOL_AUTHOR_AH = 0.88  # yazarların etiketi: %80 × 1,1 Ah
PAPER_CELLS = 124
CURRENT_TOL_A = 0.05
OUTLIER_FRAC = 0.10
RECOVERY_FRAC = 0.01
QD_VALID = (0.0, 1.5)  # Ah; dışı geçersiz kabul edilir

# Dosya tarihine göre batch sırası (yazarların b1/b2/b3 adlandırmasıyla aynı)
BATCHES: dict[str, int] = {"2017-05-12": 1, "2017-06-30": 2, "2018-04-12": 3}
# data.matr.io batch notu: 2018-04-12 batch'inde iç direnç darbe genişliği 33 ms, diğerlerinde 30 ms
PULSE_WIDTH_S = {1: 0.030, 2: 0.030, 3: 0.033}
SUMMARY_FIELDS = ("cycle", "QDischarge", "QCharge", "IR", "Tmax", "Tavg", "Tmin", "chargetime")
CYCLE_FIELDS = ("t", "I", "V", "T", "Qc", "Qd", "Qdlin", "Tdlin", "discharge_dQdV")

# Yazarların Python veri yükleme akışındaki adımlar (anahtarlar 0 tabanlı dosya içi sıra: b<batch>c<i>)
AUTHOR_CONTINUATIONS: dict[str, str] = {  # devam eden hücre → ilk batch'teki hücre
    "b2c7": "b1c0", "b2c8": "b1c1", "b2c9": "b1c2", "b2c15": "b1c3", "b2c16": "b1c4",
}
AUTHOR_EXCLUSIONS: dict[str, str] = {
    "b1c8": "yazarlar: %80 kapasiteye ulaşmadan durduruldu",
    "b1c10": "yazarlar: %80 kapasiteye ulaşmadan durduruldu",
    "b1c12": "yazarlar: %80 kapasiteye ulaşmadan durduruldu",
    "b1c13": "yazarlar: %80 kapasiteye ulaşmadan durduruldu",
    "b1c22": "yazarlar: %80 kapasiteye ulaşmadan durduruldu",
    "b3c2": "yazarlar: gürültülü kanal",
    "b3c23": "yazarlar: gürültülü kanal",
    "b3c32": "yazarlar: gürültülü kanal",
    "b3c37": "yazarlar: gürültülü kanal",
    "b3c42": "yazarlar: gürültülü kanal",
    "b3c43": "yazarlar: gürültülü kanal",
}
# Yazarların birleştirmede cycle_life'a eklediği sabit uzunluklar (yalnız karşılaştırma için; kullanılmaz)
AUTHOR_ADD_LEN = {"b2c7": 662, "b2c8": 981, "b2c9": 1060, "b2c15": 208, "b2c16": 482}


class SeversonFormatError(ValueError):
    """Dosya beklenen HDF5/struct yapısında değil."""


@dataclass
class RawCell:
    batch: int
    index: int  # dosya içi 0 tabanlı sıra
    barcode: str | None
    channel_id: float | None
    policy: str | None
    cycle_life: float | None
    summary: dict[str, np.ndarray]
    cycles: list[dict[str, np.ndarray]] | None = None
    file_id: str = ""

    @property
    def key(self) -> str:
        return f"b{self.batch}c{self.index}"


# --------------------------------------------------------------------------- HDF5 okuma


MATLAB_OPAQUE_HEADER = 0xDD000000  # v7.3 dosyalarında MATLAB nesne başvurusunun ilk sözcüğü (ör. string barkod)


def _chars(arr) -> str | None:
    a = np.asarray(arr).ravel()
    if a.size == 0:
        return None
    if a.dtype.kind in "SO":
        s = b"".join(x if isinstance(x, bytes) else bytes(str(x), "utf-8") for x in a).decode("utf-8", "replace")
    else:
        v = a.astype(float)
        v = v[np.isfinite(v)]
        if v.size and v[0] == MATLAB_OPAQUE_HEADER:  # MATLAB string nesnesi (MCOS): içerik MATLAB olmadan çözülemez
            return None
        if v.size and (v >= 0).all() and (v < 0x110000).all() and (v == np.round(v)).all():
            s = "".join(chr(int(x)) for x in v if int(x) != 0)
        else:  # bazı dosyalarda alan (ör. barcode) karakter dizisi değil sayı olarak saklanmış
            s = " ".join(f"{x:.0f}" if float(x).is_integer() else f"{x:g}" for x in v)
    s = s.strip()
    return s or None


def _scalar(arr) -> float | None:
    a = np.asarray(arr, dtype=float).ravel()
    return float(a[0]) if a.size and np.isfinite(a[0]) else None


def read_batch(path: str | Path, include_cycles: bool = False) -> list[RawCell]:
    """Bir batch dosyasını okur. ``h5py`` gerekir (``pip install h5py``)."""
    try:
        import h5py
    except ImportError:  # pragma: no cover - ortam bağımlı
        raise ImportError("Severson dosyaları MATLAB 7.3 (HDF5) biçiminde; okumak için h5py gerekir: pip install h5py") from None
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Severson dosyası bulunamadı: {path} (önce `python -m src.data.acquire download --dataset severson`)")
    date = next((d for d in BATCHES if path.name.startswith(d)), None)
    if date is None:
        raise SeversonFormatError(f"{path.name}: dosya adı bilinen bir batch tarihiyle başlamıyor ({list(BATCHES)})")
    try:
        f = h5py.File(path, "r")
    except OSError as e:
        raise SeversonFormatError(f"{path.name}: HDF5 olarak açılamadı ({e}); MATLAB 7.3 dosyası mı?") from None
    with f:
        if "batch" not in f:
            raise SeversonFormatError(f"{path.name}: 'batch' yapısı yok; üst düzey anahtarlar {list(f.keys())}")
        b = f["batch"]
        missing = [k for k in ("summary", "cycle_life", "policy_readable") if k not in b]
        if missing:
            raise SeversonFormatError(f"{path.name}: 'batch' içinde eksik alanlar {missing}")
        cells = []
        for i in range(b["summary"].shape[0]):
            summ = f[b["summary"][i, 0]]
            summary = {k: np.asarray(summ[k][()], dtype=float).ravel() for k in SUMMARY_FIELDS if k in summ}
            cycles = None
            if include_cycles and "cycles" in b:
                cg = f[b["cycles"][i, 0]]
                n = cg["I"].shape[0] if "I" in cg else 0
                cycles = [{k: np.asarray(f[cg[k][j, 0]][()], dtype=float).ravel() for k in CYCLE_FIELDS if k in cg} for j in range(n)]
            cells.append(RawCell(
                batch=BATCHES[date], index=i,
                barcode=_chars(f[b["barcode"][i, 0]][()]) if "barcode" in b else None,
                channel_id=_scalar(f[b["channel_id"][i, 0]][()]) if "channel_id" in b else None,
                policy=_chars(f[b["policy_readable"][i, 0]][()]),
                cycle_life=_scalar(f[b["cycle_life"][i, 0]][()]),
                summary=summary, cycles=cycles, file_id=f"severson_{date}",
            ))
    return cells


# --------------------------------------------------------------------------- kimlik ve birleştirme


@dataclass
class PhysicalCell:
    canonical_cell_id: str
    segments: list[RawCell]
    identity_check: str  # barkod doğrulamasının sonucu
    status: str = "included"
    reason: str = ""


@dataclass
class SeversonQC:
    file_counts: dict[str, int] = field(default_factory=dict)
    identity: list[dict] = field(default_factory=list)
    undocumented_barcode_repeats: list[list[str]] = field(default_factory=list)
    missing_author_keys: list[str] = field(default_factory=list)
    per_cell: dict[str, dict] = field(default_factory=dict)
    units: dict[str, str] = field(default_factory=dict)
    counts: dict[str, int] = field(default_factory=dict)


def link_cells(raw: list[RawCell], qc: SeversonQC) -> list[PhysicalCell]:
    """Devam eden hücreleri birleştirir ve barkodla doğrular; kanonik hücre kimliği üretir.

    Kanonik kimlik barkoddur (fiziksel hücre etiketi). Barkod yoksa ilk parçanın anahtarı kullanılır.
    Böylece aynı fiziksel hücrenin iki batch'teki parçaları tek ``cell_id`` altında toplanır ve
    biri eğitimde, diğeri testte bulunamaz.
    """
    by_key = {c.key: c for c in raw}
    children: dict[str, list[RawCell]] = {}
    absorbed: set[str] = set()
    for child, parent in AUTHOR_CONTINUATIONS.items():
        if child not in by_key or parent not in by_key:
            qc.missing_author_keys += [k for k in (child, parent) if k not in by_key]
            continue
        c, p = by_key[child], by_key[parent]
        if c.barcode and p.barcode:
            check = "barkod eşleşti" if c.barcode == p.barcode else "BARKOD UYUŞMUYOR"
        else:
            check = "barkod yok; yazar listesine dayanıldı"
        qc.identity.append({"continuation": child, "of": parent, "barcode_child": c.barcode, "barcode_parent": p.barcode, "check": check})
        if check == "BARKOD UYUŞMUYOR":
            raise SeversonFormatError(f"{child} → {parent} birleştirmesinde barkodlar farklı ({c.barcode} ≠ {p.barcode}); birleştirme yapılmadı")
        children.setdefault(parent, []).append(c)
        absorbed.add(child)

    # Yazar listesinde olmayan barkod tekrarları (olası belgelenmemiş devam) raporlanır
    groups: dict[str, list[str]] = {}
    for c in raw:
        if c.barcode:
            groups.setdefault(c.barcode, []).append(c.key)
    documented = {frozenset((ch, pa)) for ch, pa in AUTHOR_CONTINUATIONS.items()}
    for keys in groups.values():
        if len(keys) > 1 and frozenset(keys) not in documented:
            qc.undocumented_barcode_repeats.append(sorted(keys))

    cells: list[PhysicalCell] = []
    for c in sorted(raw, key=lambda x: (x.batch, x.index)):
        if c.key in absorbed:
            continue
        segs = [c] + sorted(children.get(c.key, []), key=lambda x: x.batch)
        check = next((i["check"] for i in qc.identity if i["of"] == c.key), "tek parça")
        cells.append(PhysicalCell(c.barcode or c.key, segs, check))
    ids = [p.canonical_cell_id for p in cells]
    dup = {i for i in ids if ids.count(i) > 1}
    for p in cells:  # barkod iki ayrı fiziksel hücrede tekrar ediyorsa kimliği anahtarla ayrıştır
        if p.canonical_cell_id in dup:
            p.canonical_cell_id = f"{p.canonical_cell_id}_{p.segments[0].key}"
    return cells


def apply_exclusions(cells: list[PhysicalCell], policy: str) -> None:
    if policy not in ("authors", "none"):
        raise ValueError("exclude 'authors' veya 'none' olmalı")
    for p in cells:
        reason = AUTHOR_EXCLUSIONS.get(p.segments[0].key)
        if reason:
            p.reason = reason
            p.status = "excluded" if policy == "authors" else "included (yazar dışlaması uygulanmadı)"


# --------------------------------------------------------------------------- ortak şemaya dönüşüm


def _summary_frame(seg: RawCell, qc_cell: dict) -> pd.DataFrame:
    s = seg.summary
    if "QDischarge" not in s:
        raise SeversonFormatError(f"{seg.key}: summary.QDischarge yok; alanlar {list(s)}")
    lens = {k: len(v) for k, v in s.items()}
    n = min(lens.values())
    if len(set(lens.values())) > 1:
        qc_cell.setdefault("summary_length_mismatch", []).append({seg.key: lens})
    df = pd.DataFrame({k: v[:n] for k, v in s.items()})
    df["segment"] = seg.key
    df["batch"] = seg.batch
    df["position"] = np.arange(n)
    return df


def _infer_cycle_units(cells: list[PhysicalCell], qc: SeversonQC) -> tuple[float, float]:
    """Döngü içi zaman (dk/s) ve akım (C/A) birimlerini veriden çıkarır; seçimi raporlar."""
    t_max, i_dis = [], []
    for p in cells:
        for seg in p.segments:
            for cyc in (seg.cycles or [])[1:50]:
                t, i = cyc.get("t"), cyc.get("I")
                if t is not None and len(t):
                    t_max.append(np.nanmax(t) - np.nanmin(t))
                if i is not None and len(i):
                    neg = i[i < -0.5]
                    if len(neg):
                        i_dis.append(np.median(neg))
    t_scale, i_scale = 60.0, 1.0
    if t_max:
        med = float(np.median(t_max))
        t_scale = 60.0 if med < 300 else 1.0
        qc.units["t"] = f"döngü süresi medyanı {med:.1f} → {'dakika' if t_scale == 60 else 'saniye'}"
    if i_dis:
        med = float(np.median(i_dis))
        if abs(med + 4.0) < 0.15:
            i_scale = NOMINAL_CAPACITY_AH
            qc.units["I"] = f"deşarj akımı medyanı {med:.2f} ≈ −4 → C-oranı kabul edildi, ×1,1 A"
        else:
            qc.units["I"] = f"deşarj akımı medyanı {med:.2f} → amper kabul edildi"
    return t_scale, i_scale


def build(raw: list[RawCell], exclude: str = "authors", include_timeseries: bool = False) -> tuple[CellBundle, pd.DataFrame, SeversonQC]:
    qc = SeversonQC()
    for c in raw:
        qc.file_counts[c.file_id] = qc.file_counts.get(c.file_id, 0) + 1
    cells = link_cells(raw, qc)
    apply_exclusions(cells, exclude)
    t_scale, i_scale = _infer_cycle_units(cells, qc) if include_timeseries else (60.0, 1.0)

    cell_rows, cyc_rows, res_rows, ts_parts, manifest = [], [], [], [], []
    for p in cells:
        qcc: dict[str, Any] = {}
        qc.per_cell[p.canonical_cell_id] = qcc
        frames = [_summary_frame(s, qcc) for s in p.segments]
        summ = pd.concat(frames, ignore_index=True)
        qcc["first_source_cycle"] = {f["segment"].iloc[0]: (None if "cycle" not in f or pd.isna(f["cycle"].iloc[0]) else int(f["cycle"].iloc[0])) for f in frames if len(f)}
        manifest.append({
            "canonical_cell_id": p.canonical_cell_id, "segments": "+".join(s.key for s in p.segments),
            "files": ";".join(dict.fromkeys(s.file_id for s in p.segments)), "barcode": p.segments[0].barcode,
            "channel_ids": ";".join("" if s.channel_id is None else str(int(s.channel_id)) for s in p.segments),
            "policy": p.segments[0].policy, "status": p.status, "reason": p.reason, "identity_check": p.identity_check,
            "n_cycles": len(summ), "source_cycle_life": p.segments[0].cycle_life,
            "author_cycle_life_after_merge": (p.segments[0].cycle_life or 0) + sum(AUTHOR_ADD_LEN.get(s.key, 0) for s in p.segments[1:])
            if p.segments[0].cycle_life is not None else None,
        })
        if not p.status.startswith("included"):
            continue
        qd = summ["QDischarge"].astype(float)
        bad = ~qd.between(*QD_VALID, inclusive="neither")
        qcc["invalid_capacity"] = int(bad.sum())
        flags = np.where(bad, int(QualityFlag.MISSING_MEASUREMENT), 0)
        starts = summ["segment"].ne(summ["segment"].shift()) & (summ.index > 0)
        flags = flags | np.where(starts, int(QualityFlag.RESUMED), 0)  # devam eden batch'in ilk döngüsü
        qd_clean = qd.where(~bad)
        med = qd_clean.rolling(7, center=True, min_periods=3).median()
        out = (qd_clean - med).abs() > OUTLIER_FRAC * NOMINAL_CAPACITY_AH
        flags = flags | np.where(out, int(QualityFlag.CAPACITY_OUTLIER), 0)
        qcc["capacity_outliers"] = int(out.sum())
        jumps = qd_clean.diff() > RECOVERY_FRAC * NOMINAL_CAPACITY_AH
        qcc["capacity_jumps"] = [int(j) + 1 for j in np.flatnonzero(jumps.to_numpy())]  # bilgisayar yeniden başlatmaları vb.
        n = len(summ)
        cyc_rows.append(pd.DataFrame({
            "dataset_id": "severson", "cell_id": p.canonical_cell_id, "cycle_index": np.arange(1, n + 1, dtype="int64"),
            "source_cycle_id": [f"{seg}:{'' if pd.isna(c) else int(c)}" for seg, c in zip(summ["segment"], summ.get("cycle", pd.Series([np.nan] * n)))],
            "cycle_type": "cycle", "test_time_s": np.nan,
            "charge_capacity_Ah": summ["QCharge"].where(summ["QCharge"].between(0, 500)) if "QCharge" in summ else np.nan,
            "discharge_capacity_Ah": qd_clean,
            "charge_time_s": summ["chargetime"] * 60.0 if "chargetime" in summ else np.nan,  # kaynak: dakika
            "discharge_time_s": np.nan, "discharge_current_A": np.nan,
            "temperature_mean_C": summ["Tavg"].where(summ["Tavg"].between(-40, 100)) if "Tavg" in summ else np.nan,
            "temperature_max_C": summ["Tmax"].where(summ["Tmax"].between(-40, 100)) if "Tmax" in summ else np.nan,
            "ambient_temperature_C": AMBIENT_C, "quality_flag": flags.astype("int64"),
        }))
        if "IR" in summ:
            ir = summ["IR"].astype(float)
            ok = ir.gt(0) & ir.lt(10)
            qcc["ir_missing"] = int((~ok).sum())
            res_rows.append(pd.DataFrame({
                "dataset_id": "severson", "cell_id": p.canonical_cell_id, "cycle_index": np.arange(1, n + 1, dtype="int64")[ok.to_numpy()],
                "measurement_id": 0, "method": "dc_pulse", "value_Ohm": ir[ok].to_numpy(), "frequency_Hz": np.nan, "soc_pct": np.nan,
                "pulse_width_s": summ["batch"][ok].map(PULSE_WIDTH_S).to_numpy(), "measured_at_utc": pd.NaT,
            }))
        if include_timeseries:
            ts_parts += _timeseries(p, summ, t_scale, i_scale, qcc)
        cell_rows.append({
            "dataset_id": "severson", "cell_id": p.canonical_cell_id, "chemistry": "LFP", "nominal_capacity_Ah": NOMINAL_CAPACITY_AH,
            "form_factor": "cylindrical_18650", "manufacturer_model": "A123 APR18650M1A",
            "batch_id": "+".join(dict.fromkeys(f"batch{s.batch}" for s in p.segments)),
            "protocol": f"fastcharge:{p.segments[0].policy};discharge_4C_to_2.0V",
            "ambient_temperature_C": AMBIENT_C, "source_files": ";".join(dict.fromkeys(s.file_id for s in p.segments)),
            "notes": f"parçalar {'+'.join(s.key for s in p.segments)}; kimlik: {p.identity_check}" + (f"; {p.reason}" if p.reason else ""),
        })

    qc.counts = {
        "paper": PAPER_CELLS,
        "raw_records": len(raw),
        "physical_cells": len(cells),
        "included": sum(p.status.startswith("included") for p in cells),
        "excluded": sum(p.status == "excluded" for p in cells),
    }
    if not cell_rows:
        raise SeversonFormatError("Dahil edilen hücre kalmadı")
    resistance = pd.concat(res_rows, ignore_index=True) if res_rows else empty_frame(RESISTANCE)
    resistance["measured_at_utc"] = pd.Series(pd.NaT, index=resistance.index, dtype="datetime64[ns, UTC]")
    cycles = pd.concat(cyc_rows, ignore_index=True)
    cycles["start_time_utc"] = pd.Series(pd.NaT, index=cycles.index, dtype="datetime64[ns, UTC]")
    ts = (pd.concat(ts_parts, ignore_index=True) if ts_parts else empty_frame(TIMESERIES)) if include_timeseries else None
    bundle = CellBundle(cells=pd.DataFrame(cell_rows), cycles=cycles, resistance=resistance.astype({"cycle_index": "int64", "measurement_id": "int64"}), timeseries=ts)
    return bundle, pd.DataFrame(manifest), qc


def _timeseries(p: PhysicalCell, summ: pd.DataFrame, t_scale: float, i_scale: float, qcc: dict) -> list[pd.DataFrame]:
    """Döngü içi örnekler; summary satırıyla konum üzerinden eşlenir (uzunluk farkı raporlanır)."""
    out, k = [], 0
    excluded = []
    for seg in p.segments:
        n_summ = int((summ["segment"] == seg.key).sum())
        cycles = seg.cycles or []
        if cycles and len(cycles) != n_summ:
            qcc.setdefault("cycles_vs_summary", []).append({seg.key: (len(cycles), n_summ)})
        for j in range(n_summ):
            k += 1
            if j >= len(cycles):
                continue
            c = cycles[j]
            if any(x not in c for x in ("t", "I", "V")):
                continue
            n = min(len(c["t"]), len(c["I"]), len(c["V"]))
            t, i, v = c["t"][:n] * t_scale, c["I"][:n] * i_scale, c["V"][:n]
            ok = np.isfinite(t) & np.isfinite(i) & np.isfinite(v) & (v >= 0) & (v <= 5)
            t, i, v = t[ok], i[ok], v[ok]
            if len(t) < 2 or (np.diff(t) < 0).any():
                excluded.append(k)
                continue
            temp = c["T"][:n][ok] if "T" in c and len(c["T"]) >= n else np.full(len(t), np.nan)
            temp = np.where((temp >= -40) & (temp <= 100), temp, np.nan)
            q = lambda key: c[key][:n][ok] - c[key][:n][ok][0] if key in c and len(c[key]) >= n else np.full(len(t), np.nan)  # noqa: E731
            out.append(pd.DataFrame({
                "dataset_id": "severson", "cell_id": p.canonical_cell_id, "cycle_index": k, "sample_index": np.arange(len(t), dtype="int64"),
                "elapsed_time_s": t - t[0], "voltage_V": v, "current_A": i, "temperature_C": temp,
                "step_type": np.where(i > CURRENT_TOL_A, "charge", np.where(i < -CURRENT_TOL_A, "discharge", "rest")),
                "charge_capacity_Ah": np.clip(q("Qc"), 0, None), "discharge_capacity_Ah": np.clip(q("Qd"), 0, None),
            }))
    if excluded:
        qcc["timeseries_excluded"] = excluded
    return out


# --------------------------------------------------------------------------- yazar ayrımı


def author_split_cells(manifest: pd.DataFrame) -> dict[str, list[str]]:
    """Makaledeki eğitim / birincil test / ikincil test ayrımını kanonik kimliklere çevirir.

    Yazarların akışında hücreler, dışlama ve birleştirmeden sonra b1 → b2 → b3 sırasıyla dizilir ve
    konumla ayrılır: birincil test = 0–82 arası çift konumlar + 83, eğitim = 1–81 arası tek konumlar,
    ikincil test = 84–123 (batch 3). Bu eşleme yalnız toplam tam olarak 124 ise geçerlidir; değilse
    hata verilir ve sayım farkı raporlanır (sayıların eşit olduğu varsayılmaz).
    """
    excluded = manifest[manifest["status"] == "excluded"]
    order = manifest[manifest["status"] != "excluded"].copy()
    order["_b"] = order["segments"].str.extract(r"^b(\d+)c(\d+)").astype(int).apply(tuple, axis=1)
    order = order.sort_values("_b")
    ids = order["canonical_cell_id"].tolist()
    if len(ids) != PAPER_CELLS:
        raise SeversonFormatError(f"Yazar ayrımı konumsaldır ve {PAPER_CELLS} hücre ister; elde {len(ids)} hücre var "
                                  f"(dışlanan {len(excluded)}). Fark docs/adapters/severson.md'deki sayım tablosunda raporlanmalı.")
    test = [ids[i] for i in range(0, 83, 2)] + [ids[83]]
    train = [ids[i] for i in range(1, 82, 2)]
    secondary = ids[84:]
    return {"train": train, "primary_test": test, "secondary_test": secondary}


def author_split_manifest(manifest: pd.DataFrame):
    from src.splits import Fold, SplitManifest, cell_key

    s = author_split_cells(manifest)
    key = lambda ids: [cell_key("severson", i) for i in ids]  # noqa: E731
    m = SplitManifest(
        name="author_reference__severson", family="author_reference", sources=["severson"], target="severson",
        strategy="severson2019_positional", seed=0,
        folds=[Fold(0, key(s["train"]), [], key(s["primary_test"])), Fold(1, key(s["train"]), [], key(s["secondary_test"]))],
        access_rules={"test": "DataAccessGuard.freeze() sonrasında; model seçimi yalnız eğitim hücreleriyle"},
    )
    m.validate()
    return m


# --------------------------------------------------------------------------- adaptör ve komut satırı


class SeversonAdapter(BaseAdapter):
    dataset_id = "severson"

    def __init__(self, data_root: str | Path | None = None, exclude: str = "authors", verify_checksums: bool = True,
                 manifest: str | Path | None = None, raw: list[RawCell] | None = None):
        from src.data.acquire import DEFAULT_DATA_ROOT, DEFAULT_MANIFEST, read_manifest

        super().__init__(data_root if data_root is not None else DEFAULT_DATA_ROOT)
        self.exclude = exclude
        self.verify_checksums = verify_checksums
        self._entries = [e for e in read_manifest(manifest or DEFAULT_MANIFEST) if e.dataset == "severson"]
        self._raw = raw  # test ve önbellek için: dosya okumadan RawCell listesi
        self.cell_manifest: pd.DataFrame | None = None
        self.qc: SeversonQC | None = None
        self.file_sha256: dict[str, str] = {}

    def _load_raw(self, include_cycles: bool) -> list[RawCell]:
        if self._raw is not None:
            return self._raw
        raw = []
        for e in self._entries:
            p = self.data_root / e.relpath
            if p.exists():
                h = hashlib.sha256()
                with open(p, "rb") as fh:
                    for chunk in iter(lambda: fh.read(1 << 22), b""):
                        h.update(chunk)
                self.file_sha256[e.file_id] = h.hexdigest()
                if self.verify_checksums and e.sha256 and e.sha256 != self.file_sha256[e.file_id]:
                    raise SeversonFormatError(f"{p.name}: SHA-256 manifestle uyuşmuyor")
            raw += read_batch(p, include_cycles=include_cycles)
        return raw

    def _read(self, include_timeseries: bool) -> CellBundle:
        bundle, self.cell_manifest, self.qc = build(self._load_raw(include_timeseries), self.exclude, include_timeseries)
        return bundle


def write_report(ad: SeversonAdapter, bundle: CellBundle, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    m, qc = ad.cell_manifest, ad.qc
    m.to_csv(out_dir / "severson_cell_manifest.csv", index=False)
    bundle.cycles[["cell_id", "cycle_index", "source_cycle_id", "discharge_capacity_Ah", "quality_flag"]].to_csv(out_dir / "severson_capacity.csv", index=False)
    lines = ["# MIT-Stanford (Severson) adaptörü raporu", "", "## Hücre sayıları (eşit oldukları varsayılmaz)", "",
             "| Aşama | Sayı |", "|---|---|", f"| Makalede | {qc.counts['paper']} |"]
    lines += [f"| Dosyada: {k} | {v} |" for k, v in sorted(qc.file_counts.items())]
    lines += [f"| Dosyalardaki kayıt toplamı | {qc.counts['raw_records']} |", f"| Birleştirme sonrası fiziksel hücre | {qc.counts['physical_cells']} |",
              f"| Dışlanan (yazar listesi) | {qc.counts['excluded']} |", f"| Analize alınan | {qc.counts['included']} |", "",
              "## Kimlik doğrulaması (devam eden hücreler)", ""]
    lines += [f"- {i['continuation']} → {i['of']}: {i['check']} ({i['barcode_child']} / {i['barcode_parent']})" for i in qc.identity] or ["- yok"]
    lines += ["", f"Yazar listesinde olmayan barkod tekrarları: {qc.undocumented_barcode_repeats or 'yok'}",
              f"Dosyada bulunamayan yazar anahtarları: {qc.missing_author_keys or 'yok'}", f"Birim çıkarımları: {qc.units or 'zaman serisi okunmadı'}", "",
              "## Dışlanan hücreler", ""]
    ex = m[m["status"] == "excluded"]
    lines += [f"- {r.canonical_cell_id} ({r.segments}): {r.reason}" for r in ex.itertuples()] or ["- yok"]
    lines += ["", "## Hücre başına kalite", ""]
    lines += [f"- {cid}: {json.dumps(v, ensure_ascii=False, default=str)}" for cid, v in qc.per_cell.items() if v]
    path = out_dir / "severson_qc.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m src.data.adapters.severson", description="Severson verisini ortak şemaya çevir")
    p.add_argument("command", choices=["report", "convert", "author-split"])
    p.add_argument("--data-root", default=None)
    p.add_argument("--exclude", choices=["authors", "none"], default="authors")
    p.add_argument("--out", default="reports/data/severson")
    p.add_argument("--no-verify", action="store_true")
    a = p.parse_args(argv)
    ad = SeversonAdapter(a.data_root, exclude=a.exclude, verify_checksums=not a.no_verify)
    bundle = ad.load(include_timeseries=a.command == "convert")
    out = Path(a.out)
    if a.command == "convert":
        out.mkdir(parents=True, exist_ok=True)
        for name, df in bundle.tables().items():
            df.to_csv(out / f"{name}.csv", index=False)
        print(f"Tablolar yazıldı: {out}")
    elif a.command == "author-split":
        from src.splits import SPLITS_DIR

        m = author_split_manifest(ad.cell_manifest)
        path = SPLITS_DIR / f"{m.name}.json"
        path.write_text(json.dumps(m.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Yazar ayrımı yazıldı ve doğrulandı: {path}")
    else:
        print(f"Rapor: {write_report(ad, bundle, out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
