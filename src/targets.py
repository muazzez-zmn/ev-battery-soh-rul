"""SOH, EOL ve RUL hedeflerinin üretimi ve sızıntı kontrolleri.

Tanımlar (ayrıntı: ``docs/target_protocol.md``):

- Etiket döngüsü ``n``: hücrenin **geçerli** (kapasite ölçen, yaşlandırma) döngüleri 1'den
  başlayarak sayılır. Kalibrasyon, kopya, kapasitesi eksik veya kısmi döngüler sayılmaz.
- ``SOH(n) = 100 × Q(n) / Q_ref`` (yüzde). ``Q`` deşarj kapasitesidir.
- ``Q_ref``: ``nominal`` (ana protokol) veya ``early_reference`` (ilk K geçerli döngünün medyanı).
- EOL: SOH'un eşiğin **altına indiği ve altında kaldığı** ilk etiket döngüsü (kalıcılık kuralı).
- ``RUL(n) = n_EOL − n``, yalnız ``n < n_EOL`` ve EOL gözlendiyse. Birim: geçerli döngü sayısı.
- EOL gözlenmeyen hücre **sağdan sansürlüdür**; son kayıt EOL sayılmaz, RUL hesaplanmaz.
  Bunun yerine ``rul_lower_bound = n_son − n`` verilir (yalnız isteğe bağlı survival analizi için).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Literal

import numpy as np
import pandas as pd
import yaml

from src.data.schema import CellBundle, QualityFlag

# Etiket üretiminde dışlanan döngüler. CAPACITY_OUTLIER döngüleri SOH etiketinde tutulur ama
# EOL geçişini tek başına tetikleyemez (kalıcılık kuralı bunu zaten engeller).
LABEL_EXCLUDE_FLAGS = (
    QualityFlag.MISSING_MEASUREMENT | QualityFlag.DUPLICATE | QualityFlag.NON_AGING | QualityFlag.PARTIAL_CYCLE
)

Task = Literal["soh", "rul", "early_life"]


@dataclass(frozen=True)
class TargetConfig:
    q_ref_method: Literal["nominal", "early_reference"] = "nominal"
    eol_threshold_pct: float = 80.0
    persistence: int = 3  # eşik altında kalınması gereken ardışık geçerli döngü sayısı (geçiş dahil)
    early_reference_cycles: int = 5  # early_reference için kullanılan ilk geçerli döngü sayısı
    min_reference_cycles: int = 3  # bu kadar geçerli döngü yoksa Q_ref eksik sayılır
    early_life_cycles: int = 100  # T3: tahmin için kullanılabilecek ilk N geçerli döngü
    # Fiziksel olarak olanaksız kapasite ölçümleri etiketlenmez (bkz. docs/target_protocol.md, "Olanaksız ölçümler"):
    soh_min_pct: float = 5.0  # bunun altı kapasite ölçümü değil, yarıda kesilmiş deşarjdır
    soh_max_pct: float = 115.0  # nominalin %15'inden fazla kapasite birleşmiş döngü ya da kayıt hatasıdır
    spike_tol_pct: float = 15.0  # iki komşusundan da bu kadar yüzde puan ayrılan tek döngü sıçrama sayılır

    @classmethod
    def from_dict(cls, d: dict) -> "TargetConfig":
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


CELL_LABEL_COLUMNS = [
    "dataset_id", "cell_id", "q_ref_method", "q_ref_Ah", "eol_threshold_pct", "n_valid_cycles",
    "eol_cycle", "eol_observed", "eol_at_end_of_test", "censored", "last_valid_cycle", "exclusion_reason",
    "n_implausible",
]
CYCLE_LABEL_COLUMNS = [
    "dataset_id", "cell_id", "cycle_index", "label_cycle", "soh_pct", "rul_cycles", "rul_lower_bound", "censored",
]


def valid_label_cycles(cycles: pd.DataFrame) -> pd.Series:
    """Etiket üretiminde kullanılabilecek döngülerin maskesi."""
    flags = cycles["quality_flag"].astype(int)
    return (
        cycles["discharge_capacity_Ah"].notna()
        & ((flags & int(LABEL_EXCLUDE_FLAGS)) == 0)
        & cycles["cycle_type"].isin(["cycle", "discharge"])
    )


def first_sustained_crossing(soh: np.ndarray, threshold: float, persistence: int) -> tuple[int | None, bool]:
    """Eşiğin kalıcı olarak altına inilen ilk konumu (0 tabanlı) döndürür.

    Konum ``i`` için ``soh[i : i + persistence]`` dizisinin tamamı eşik altında olmalıdır.
    Test, ``persistence`` dolmadan bitiyorsa ve kalan **tüm** döngüler eşik altındaysa geçiş
    kabul edilir; ikinci dönüş değeri ``True`` olur (``eol_at_end_of_test``).
    """
    below = soh < threshold
    for i in np.flatnonzero(below):
        window = below[i : i + persistence]
        if window.all():
            return int(i), len(window) < persistence
    return None, False


def implausible_soh(soh: np.ndarray, cfg: TargetConfig) -> np.ndarray:
    """Olanaksız SOH değerlerinin maskesi: mutlak sınır dışı değerler ve tek döngülük sıçramalar.

    Sıçrama: sınır içindeki komşularının ikisinden de aynı yönde ``spike_tol_pct``'den fazla ayrılan,
    komşuları ise birbirine yakın olan döngü (uçlarda sonraki/önceki iki döngüye bakılır). Kalıcı
    düşüşler (diz noktası) ve dinlenme sonrası küçük toparlanmalar bu tanıma girmez.
    """
    soh = np.asarray(soh, dtype=float)
    out = ~((soh >= cfg.soh_min_pct) & (soh <= cfg.soh_max_pct))
    idx = np.flatnonzero(~out)
    v = soh[idx]
    tol = cfg.spike_tol_pct
    spike = np.zeros(len(v), dtype=bool)
    for k in range(len(v)):
        if 0 < k < len(v) - 1:
            a, b = v[k] - v[k - 1], v[k] - v[k + 1]
            spike[k] = a * b > 0 and min(abs(a), abs(b)) > tol and abs(v[k - 1] - v[k + 1]) < tol
        elif len(v) >= 3:
            n1, n2 = (v[1], v[2]) if k == 0 else (v[-2], v[-3])
            spike[k] = abs(v[k] - n1) > tol and abs(n1 - n2) < tol
    out[idx[spike]] = True
    return out


def _q_ref(cap: np.ndarray, nominal: float, cfg: TargetConfig) -> float:
    if cfg.q_ref_method == "nominal":
        return float(nominal) if np.isfinite(nominal) and nominal > 0 else np.nan
    first = cap[: cfg.early_reference_cycles]
    if len(first) < cfg.min_reference_cycles:
        return np.nan  # tahmin edilmez; hücre "missing_reference" ile dışlanır
    return float(np.median(first))


def build_labels(bundle: CellBundle, cfg: TargetConfig = TargetConfig()) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(hücre etiketleri, döngü etiketleri) döndürür. Girdi tablolarını değiştirmez."""
    cells = bundle.cells.set_index(["dataset_id", "cell_id"])
    cyc = bundle.cycles.sort_values(["dataset_id", "cell_id", "cycle_index"])
    cell_rows, cycle_parts = [], []
    for (ds, cell), g in cyc.groupby(["dataset_id", "cell_id"], sort=False):
        g = g[valid_label_cycles(g)]
        cap = g["discharge_capacity_Ah"].to_numpy(float)
        nominal = cells.loc[(ds, cell), "nominal_capacity_Ah"] if (ds, cell) in cells.index else np.nan
        q_ref = _q_ref(cap, nominal, cfg)
        n_bad = 0
        if len(g) and np.isfinite(q_ref):
            bad = implausible_soh(100.0 * cap / q_ref, cfg)
            n_bad = int(bad.sum())
            g, cap = g[~bad], cap[~bad]
            if cfg.q_ref_method != "nominal":  # erken referans olanaksız döngüler çıkarıldıktan sonra yeniden hesaplanır
                q_ref = _q_ref(cap, nominal, cfg)
        row = dict(
            dataset_id=ds, cell_id=cell, q_ref_method=cfg.q_ref_method, q_ref_Ah=q_ref,
            eol_threshold_pct=cfg.eol_threshold_pct, n_valid_cycles=len(g), eol_cycle=np.nan,
            eol_observed=False, eol_at_end_of_test=False, censored=False,
            last_valid_cycle=len(g) if len(g) else np.nan, exclusion_reason=None, n_implausible=n_bad,
        )
        if len(g) == 0:
            row["exclusion_reason"] = "no_valid_cycles"
            cell_rows.append(row)
            continue
        if not np.isfinite(q_ref):
            row["exclusion_reason"] = "missing_reference"
            cell_rows.append(row)
            continue

        n = np.arange(1, len(g) + 1)
        soh = 100.0 * cap / q_ref
        pos, at_end = first_sustained_crossing(soh, cfg.eol_threshold_pct, cfg.persistence)
        if pos is None:
            row.update(censored=True, exclusion_reason="censored")
            rul = np.full(len(n), np.nan)
            lower = (len(g) - n).astype(float)
        else:
            n_eol = int(n[pos])
            row.update(eol_cycle=n_eol, eol_observed=True, eol_at_end_of_test=at_end)
            rul = np.where(n < n_eol, n_eol - n, np.nan).astype(float)
            lower = np.full(len(n), np.nan)
        cell_rows.append(row)
        cycle_parts.append(
            pd.DataFrame(
                dict(
                    dataset_id=ds, cell_id=cell, cycle_index=g["cycle_index"].to_numpy(), label_cycle=n,
                    soh_pct=soh, rul_cycles=rul, rul_lower_bound=lower, censored=row["censored"],
                )
            )
        )
    cell_labels = pd.DataFrame(cell_rows, columns=CELL_LABEL_COLUMNS)
    cycle_labels = (
        pd.concat(cycle_parts, ignore_index=True)[CYCLE_LABEL_COLUMNS]
        if cycle_parts
        else pd.DataFrame(columns=CYCLE_LABEL_COLUMNS)
    )
    return cell_labels, cycle_labels


def exclusion_summary(cell_labels: pd.DataFrame) -> pd.DataFrame:
    """Veri seti başına: toplam, EOL gözlenen, sansürlü ve dışlanan hücre sayıları (raporlama için)."""
    g = cell_labels.groupby("dataset_id")
    return pd.DataFrame(
        {
            "cells": g.size(),
            "eol_observed": g["eol_observed"].sum(),
            "eol_at_end_of_test": g["eol_at_end_of_test"].sum(),
            "censored": g["censored"].sum(),
            "missing_reference": g["exclusion_reason"].apply(lambda s: (s == "missing_reference").sum()),
            "no_valid_cycles": g["exclusion_reason"].apply(lambda s: (s == "no_valid_cycles").sum()),
        }
    ).astype(int)


# --------------------------------------------------------------------------- sızıntı kontrolleri

# Hedefi doğrudan veya neredeyse doğrudan yeniden üreten girdiler.
_LABEL_COLUMNS = {"soh_pct", "rul_cycles", "rul_lower_bound", "eol_cycle", "q_ref_Ah", "censored", "total_life"}
_SAME_CYCLE_CAPACITY = {
    "discharge_capacity_Ah",  # SOH etiketinin kendisi (Q_ref ile ölçeklenmiş)
    "charge_capacity_Ah",  # kulomb verimi ≈ 1 olduğundan Q(t)'nin neredeyse kopyası
    "discharge_time_s",  # sabit akımlı deşarjda Q = I × t: tam deşarj integralini yeniden üretir
    "discharge_energy_Wh",
}

FORBIDDEN_INPUTS: dict[str, set[str]] = {
    # T1: kapasite ve onu yeniden üreten büyüklükler (aynı veya önceki döngülerden, türevleri dahil) yasak.
    # Önceki döngünün kapasitesine izin vermek SOH kestirimini önemsiz bir ileri taşımaya çevirir.
    "soh": _LABEL_COLUMNS | _SAME_CYCLE_CAPACITY,
    # T2: tahmin anına kadarki kapasite geçmişi bilgi ufku içindedir; etiket sütunları yasak
    "rul": set(_LABEL_COLUMNS),
    # T3: ilk N döngüden türetilen öznitelikler (kapasite dahil) serbest; ömür ve etiketler yasak
    "early_life": set(_LABEL_COLUMNS),
}


class LeakageError(ValueError):
    pass


def check_feature_leakage(feature_columns: Iterable[str], task: Task) -> None:
    """Öznitelik listesinde görev için yasak bir girdi varsa ``LeakageError`` yükseltir.

    Türetilmiş adlar da yakalanır: öznitelik adları ``<kaynak>__<dönüşüm>`` biçimindedir
    (#11); ``discharge_capacity_Ah`` yasaksa ``discharge_capacity_Ah__lag1`` veya
    ``discharge_capacity_Ah__slope10`` da reddedilir.
    """
    forbidden = FORBIDDEN_INPUTS[task]
    bad = [col for col in feature_columns if col.partition("__")[0] in forbidden]
    if bad:
        raise LeakageError(f"{task} görevi için yasak girdiler: {sorted(bad)}")


def check_information_horizon(feature_cycles: pd.Series, prediction_cycle: pd.Series, task: Task, cfg: TargetConfig) -> None:
    """Özniteliklerin tahmin anından sonraki döngülerden gelmediğini doğrular.

    ``feature_cycles``: her öznitelik satırının kullandığı en büyük ``label_cycle``.
    ``prediction_cycle``: aynı satırın tahmin anı. T3'te tahmin anı N'dir.
    """
    limit = pd.Series(cfg.early_life_cycles, index=prediction_cycle.index) if task == "early_life" else prediction_cycle
    late = feature_cycles > limit
    if late.any():
        raise LeakageError(f"{task}: {int(late.sum())} satır tahmin anından sonraki döngüleri kullanıyor")


def leakage_checklist(features: pd.DataFrame, labels: pd.DataFrame, task: Task) -> dict[str, bool]:
    """PR/deney incelemesi için sızıntı kontrol listesi. Tüm değerler True olmalıdır."""
    out = {}
    try:
        check_feature_leakage(features.columns, task)
        out["yasak_girdi_yok"] = True
    except LeakageError:
        out["yasak_girdi_yok"] = False
    label_only = (set(CYCLE_LABEL_COLUMNS) | set(CELL_LABEL_COLUMNS)) - {"dataset_id", "cell_id", "cycle_index"}
    out["etiket_sutunu_girdide_yok"] = not (set(features.columns) & label_only)
    out["etiket_ve_girdi_ayri_tablo"] = features is not labels
    return out


def config_dict(cfg: TargetConfig) -> dict:
    return asdict(cfg)


def write_labels(cell_labels: pd.DataFrame, cycle_labels: pd.DataFrame, out_dir: str | Path, cfg: TargetConfig) -> None:
    """Etiketleri öznitelik dosyalarından **ayrı** bir klasöre yazar (ör. data/processed/labels/)."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    cell_labels.to_csv(out / "cell_labels.csv", index=False)
    cycle_labels.to_csv(out / "cycle_labels.csv", index=False)
    with open(out / "target_config.yaml", "w", encoding="utf-8") as f:
        yaml.safe_dump(config_dict(cfg), f, sort_keys=False)
