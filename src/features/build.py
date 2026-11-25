"""Ortak ve genişletilmiş öznitelik çıkarımı (#11).

Öznitelikler etiketli döngüler (``build_labels`` çıktısındaki ``label_cycle`` sırası) üzerinde, her
satır için **yalnız o satırın döngüsüne kadarki** verilerle hesaplanır:

- **Göreli değer:** Hücrenin kendi başlangıcına göre hesaplanır; başlangıç, ilk ``REF_CYCLES`` geçerli
  döngünün medyanıdır ve ``k < REF_CYCLES`` iken yalnız o ana kadarki döngüler kullanılır. Tüm
  ömür boyu min/max normalizasyonu ve geriye doldurma yoktur.
- **Pencereli istatistik:** Ortalama, eğim ve fark, ``k`` ile biten geçmiş pencerelerden hesaplanır.
- **Ad biçimi:** ``<kaynak sütun>__<dönüşüm>``. Bu biçimle ``src.targets.check_feature_leakage``
  türetilmiş adları da yakalar; örneğin T1'de (SOH) kapasiteden türetilen her öznitelik reddedilir.

Öznitelik kümeleri (``FEATURE_SETS``):

| Küme | Görev | İçerik |
|---|---|---|
| ``common`` | SOH, RUL | yaş (geçerli döngü sayısı), şarj süresinin hücrenin başlangıcına göre oranı, pencereli ortalaması, eğimi, farkı |
| ``extended`` | SOH, RUL | ``common`` + sıcaklık artışları + direnç (yöntem başına, hücrenin başlangıcına göre) |
| ``history`` | yalnız RUL | ``common`` + tahmin anına kadarki kapasite geçmişi (SOH düzeyi, eğim, düşüş) |
| ``history_extended`` | yalnız RUL | ``history`` + ``extended`` |

Gerilim pencereleri ortak kümeye alınmadı: LFP'nin düz platosu ile LCO eğrisi aynı gerilim aralığında
fiziksel olarak karşılaştırılamaz (bkz. ``docs/features.md``).

Kullanım::

    python -m src.features.build --datasets nasa calce --data-root data/raw --out reports/real/features
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.schema import CellBundle
from src.targets import TargetConfig, build_labels, check_feature_leakage

REF_CYCLES = 5  # hücre başlangıcı: ilk 5 geçerli döngünün medyanı (yalnız geçmiş)
WIN_MEAN = 10
WIN_SLOPE = 20
WIN_SLOPE_LONG = 50
KEYS = ["dataset_id", "cell_id", "cycle_index"]


# --------------------------------------------------------------------------- yalnız geçmişe bakan dönüşümler


def expanding_reference(x: pd.Series, n_ref: int = REF_CYCLES) -> pd.Series:
    """Her satırda, o ana kadarki ilk ``n_ref`` geçerli değerin medyanı (gelecek görülmez)."""
    vals = x.to_numpy(float)
    out = np.full(len(vals), np.nan)
    seen: list[float] = []
    for i, v in enumerate(vals):
        if not np.isnan(v) and len(seen) < n_ref:
            seen.append(v)
        if seen:
            out[i] = float(np.median(seen))
    return pd.Series(out, index=x.index)


def rolling_slope(y: pd.Series, t: pd.Series, window: int, min_points: int = 3) -> pd.Series:
    """``k`` ile biten son ``window`` satırda y'nin t'ye göre en küçük kareler eğimi (eksikler atlanır)."""
    yv, tv = y.to_numpy(float), t.to_numpy(float)
    out = np.full(len(yv), np.nan)
    for i in range(len(yv)):
        lo = max(0, i - window + 1)
        yy, tt = yv[lo:i + 1], tv[lo:i + 1]
        m = ~np.isnan(yy)
        if m.sum() >= min_points and np.ptp(tt[m]) > 0:
            tt_, yy_ = tt[m] - tt[m].mean(), yy[m]
            out[i] = float((tt_ * (yy_ - yy_.mean())).sum() / (tt_ ** 2).sum())
    return pd.Series(out, index=y.index)


def lag_delta(x: pd.Series, lag: int) -> pd.Series:
    return x - x.shift(lag)


def past_ffill(x: pd.Series) -> pd.Series:
    """Yalnız ileri doldurma: son ölçüm sonraki döngülere taşınır, geriye doldurma yapılmaz."""
    return x.ffill()


# --------------------------------------------------------------------------- hücre başına öznitelikler


def _cell_features(g: pd.DataFrame, nominal: float) -> pd.DataFrame:
    g = g.sort_values("label_cycle")
    out = pd.DataFrame(index=g.index)
    t = g["label_cycle"].astype(float)
    out["age__cycles"] = t

    # şarj süresi (ortak)
    ct = g["charge_time_s"].astype(float).where(lambda s: s > 0)
    rel = ct / expanding_reference(ct)
    out["charge_time_s__rel"] = rel
    out["charge_time_s__rel_mean10"] = rel.rolling(WIN_MEAN, min_periods=1).mean()
    out["charge_time_s__rel_slope20"] = rolling_slope(rel, t, WIN_SLOPE) * 100  # 100 döngü başına
    out["charge_time_s__rel_delta20"] = lag_delta(rel.rolling(WIN_MEAN, min_periods=1).mean(), WIN_SLOPE)
    out["charge_time_s__missing"] = ct.isna().astype(float)

    # sıcaklık (genişletilmiş)
    for col in ("temperature_mean_C", "temperature_max_C"):
        x = g[col].astype(float)
        out[f"{col}__delta"] = x - expanding_reference(x)
        out[f"{col}__delta_mean10"] = out[f"{col}__delta"].rolling(WIN_MEAN, min_periods=1).mean()

    # direnç (genişletilmiş): yöntem başına, yalnız geçmiş ölçümler
    for method in ("dc_pulse", "eis_re", "eis_rct"):
        col = f"resistance_{method}"
        if col in g:
            x = past_ffill(g[col].astype(float))
            out[f"{col}__rel"] = x / expanding_reference(g[col].astype(float))

    # kapasite geçmişi (yalnız RUL): tahmin anındaki döngü dahil, sonrası yok
    cap = g["discharge_capacity_Ah"].astype(float)
    soh = 100 * cap / nominal
    out["discharge_capacity_Ah__soh"] = soh
    out["discharge_capacity_Ah__soh_lag1"] = soh.shift(1)
    out["discharge_capacity_Ah__soh_mean10"] = soh.rolling(WIN_MEAN, min_periods=1).mean()
    out["discharge_capacity_Ah__slope20"] = rolling_slope(soh, t, WIN_SLOPE) * 100
    out["discharge_capacity_Ah__slope50"] = rolling_slope(soh, t, WIN_SLOPE_LONG) * 100
    out["discharge_capacity_Ah__drop"] = expanding_reference(soh) - soh.rolling(WIN_MEAN, min_periods=1).mean()
    return out


def _resistance_wide(bundle: CellBundle) -> pd.DataFrame | None:
    r = bundle.resistance
    if r is None or r.empty:
        return None
    r = r[r["method"].isin(["dc_pulse", "eis_re", "eis_rct"])]
    if r.empty:
        return None
    w = r.pivot_table(index=KEYS, columns="method", values="value_Ohm", aggfunc="median")
    w.columns = [f"resistance_{c}" for c in w.columns]
    return w.reset_index()


def build_features(bundle: CellBundle, cycle_labels: pd.DataFrame) -> pd.DataFrame:
    """Etiketli her döngü için öznitelik tablosu (KEYS + label_cycle + öznitelikler; etiket sütunu yok)."""
    lab = cycle_labels[KEYS + ["label_cycle"]]
    cols = KEYS + ["charge_time_s", "temperature_mean_C", "temperature_max_C", "discharge_capacity_Ah"]
    df = lab.merge(bundle.cycles[cols], on=KEYS, how="left")
    rw = _resistance_wide(bundle)
    if rw is not None:
        df = df.merge(rw, on=KEYS, how="left")
    nominal = bundle.cells.set_index(["dataset_id", "cell_id"])["nominal_capacity_Ah"]
    parts = []
    for (ds, cell), g in df.groupby(["dataset_id", "cell_id"], sort=False):
        f = _cell_features(g, float(nominal.loc[(ds, cell)]))
        parts.append(pd.concat([g[KEYS + ["label_cycle"]], f], axis=1))
    out = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=KEYS + ["label_cycle"])
    for c in FEATURE_CATALOG.name:  # yokluğu belirgin olsun: her veri setinde aynı sütunlar
        if c not in out:
            out[c] = np.nan
    return out[KEYS + ["label_cycle", *FEATURE_CATALOG.name]].sort_values(KEYS, ignore_index=True)


# --------------------------------------------------------------------------- katalog ve kümeler

_CAT = [
    # ad, birim, sensör, küme, maliyet, sızıntı riski, açıklama
    ("age__cycles", "döngü", "döngü sayacı", "common", "yok", "düşük", "o ana kadarki geçerli döngü sayısı"),
    ("charge_time_s__rel", "oran", "zaman", "common", "düşük", "düşük", "şarj süresi / hücrenin ilk 5 döngü medyanı"),
    ("charge_time_s__rel_mean10", "oran", "zaman", "common", "düşük", "düşük", "son 10 döngü ortalaması"),
    ("charge_time_s__rel_slope20", "oran/100 döngü", "zaman", "common", "düşük", "düşük", "son 20 döngü eğimi"),
    ("charge_time_s__rel_delta20", "oran", "zaman", "common", "düşük", "düşük", "10 döngü ortalamasının 20 döngü önceye göre farkı"),
    ("charge_time_s__missing", "0/1", "zaman", "common", "yok", "düşük", "şarj süresi eksik"),
    ("temperature_mean_C__delta", "°C", "hücre sıcaklığı", "extended", "orta", "düşük", "ortalama sıcaklık − başlangıç"),
    ("temperature_mean_C__delta_mean10", "°C", "hücre sıcaklığı", "extended", "orta", "düşük", "son 10 döngü ortalaması"),
    ("temperature_max_C__delta", "°C", "hücre sıcaklığı", "extended", "orta", "düşük", "en yüksek sıcaklık − başlangıç"),
    ("temperature_max_C__delta_mean10", "°C", "hücre sıcaklığı", "extended", "orta", "düşük", "son 10 döngü ortalaması"),
    ("resistance_dc_pulse__rel", "oran", "DC darbe direnci", "extended", "orta", "düşük", "son ölçüm / başlangıç (yalnız ileri doldurma)"),
    ("resistance_eis_re__rel", "oran", "EIS", "extended", "yüksek", "düşük", "EIS Re son ölçüm / başlangıç"),
    ("resistance_eis_rct__rel", "oran", "EIS", "extended", "yüksek", "düşük", "EIS Rct son ölçüm / başlangıç"),
    ("discharge_capacity_Ah__soh", "%", "tam deşarj kapasitesi", "history", "yüksek", "T1'de yasak", "tahmin anındaki ölçülen SOH"),
    ("discharge_capacity_Ah__soh_lag1", "%", "tam deşarj kapasitesi", "history", "yüksek", "T1'de yasak", "bir önceki döngünün SOH'u"),
    ("discharge_capacity_Ah__soh_mean10", "%", "tam deşarj kapasitesi", "history", "yüksek", "T1'de yasak", "son 10 döngü ortalama SOH"),
    ("discharge_capacity_Ah__slope20", "%/100 döngü", "tam deşarj kapasitesi", "history", "yüksek", "T1'de yasak", "son 20 döngü SOH eğimi"),
    ("discharge_capacity_Ah__slope50", "%/100 döngü", "tam deşarj kapasitesi", "history", "yüksek", "T1'de yasak", "son 50 döngü SOH eğimi"),
    ("discharge_capacity_Ah__drop", "% puan", "tam deşarj kapasitesi", "history", "yüksek", "T1'de yasak", "başlangıçtan bu yana SOH düşüşü"),
]
FEATURE_CATALOG = pd.DataFrame(_CAT, columns=["name", "unit", "sensor", "group", "cost", "leakage_risk", "description"])
FEATURE_CATALOG["available_at"] = "tahmin döngüsü k'nin sonunda; yalnız ≤ k döngüleri"

_G = FEATURE_CATALOG.groupby("group")["name"].apply(list).to_dict()
FEATURE_SETS: dict[str, list[str]] = {
    "common": _G["common"],
    "extended": _G["common"] + _G["extended"],
    "history": _G["common"] + _G["history"],
    "history_extended": _G["common"] + _G["extended"] + _G["history"],
}
TASK_FEATURE_SETS = {"soh": ("common", "extended"), "rul": ("common", "history", "history_extended")}


def feature_columns(feature_set: str, task: str) -> list[str]:
    if feature_set not in TASK_FEATURE_SETS[task]:
        raise ValueError(f"{task} görevi {feature_set!r} kümesini kullanamaz; izinli: {TASK_FEATURE_SETS[task]}")
    cols = FEATURE_SETS[feature_set]
    check_feature_leakage(cols, task)  # savunma: katalog yanlış etiketlense bile yakalanır
    return cols


# --------------------------------------------------------------------------- CLI


def write_feature_store(bundle: CellBundle, out: str | Path, target_cfg: TargetConfig) -> dict:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    cell_labels, cycle_labels = build_labels(bundle, target_cfg)
    feats = build_features(bundle, cycle_labels)
    feats.to_csv(out / "features.csv.gz", index=False)
    cycle_labels.to_csv(out / "cycle_labels.csv.gz", index=False)
    cell_labels.to_csv(out / "cell_labels.csv", index=False)
    bundle.cells.to_csv(out / "cells.csv", index=False)
    FEATURE_CATALOG.to_csv(out / "feature_catalog.csv", index=False)
    avail = feats.groupby("dataset_id")[list(FEATURE_CATALOG.name)].apply(lambda d: d.notna().mean()).T.round(3)
    avail.to_csv(out / "feature_availability.csv")
    info = {"rows": len(feats), "cells": int(feats[["dataset_id", "cell_id"]].drop_duplicates().shape[0]),
            "datasets": sorted(feats.dataset_id.unique()), "target_config": target_cfg.__dict__,
            "feature_sets": FEATURE_SETS}
    (out / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return info


def main(argv: list[str] | None = None) -> int:
    from src.analysis.eda import load_available, primary_target_config

    p = argparse.ArgumentParser(prog="python -m src.features.build")
    p.add_argument("--datasets", nargs="+", default=["nasa", "calce"])
    p.add_argument("--data-root", default=None)
    p.add_argument("--out", default="reports/real/features")
    p.add_argument("--synthetic", action="store_true", help="sentetik veriyle dene")
    a = p.parse_args(argv)
    if a.synthetic:
        from src.data.adapters.synthetic import SyntheticAdapter

        bundle = SyntheticAdapter(n_cells=12, max_cycles=300, seed=0).load()
    else:
        bundle, _, notes = load_available(a.data_root, a.datasets, include_timeseries=False)
        for n in notes:
            print(n)
    info = write_feature_store(bundle, a.out, primary_target_config())
    print(f"{info['rows']} satır, {info['cells']} hücre ({', '.join(info['datasets'])}) → {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
