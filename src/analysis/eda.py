"""Keşifsel analiz ve veri setleri arası dağılım farkları (#10).

İki ayrı görünüm üretilir; ikisi de test hücrelerinin etiketine dokunmaz.

1. **Kapsam (etiketsiz, veri seti başına):** sensörlerin bulunma oranı, örnekleme aralığı, sıcaklık
   kapsamı, direnç yöntemleri, kimya, biçim ve protokol. Yalnız :data:`INPUT_CYCLE_COLUMNS` okunur;
   kapasite ve etiket okunmaz. Bu bilgiler hedef veri setinin yayımlanmış meta verisidir.
2. **Geliştirme görünümü (senaryo başına):** ömür, SOH, döngü sayısı, başlangıç kapasitesi, protokol ve
   kalite dağılımları. Bu görünüm **yalnız** senaryonun kaynak eğitim + doğrulama hücrelerinden
   :class:`~src.splits.DataAccessGuard` üzerinden kurulur. ``guard.test`` hiçbir yerde çağrılmaz;
   erişim günlüğü karar kaydına yazılır ve ``test`` içeriyorsa çalışma durur.

EDA hiçbir hücreyi dışlamaz (``exclusion_policy: report_only``). Adaptör ve hedef katmanındaki
dışlamalar gerekçeleriyle tek bir tabloda toplanır; önceden belirlenmiş eşiklerin ihlali uyarı olarak
raporlanır.

Kullanım::

    python -m src.analysis.eda run                 # data/raw altındaki veri setleri → reports/eda/
    python -m src.analysis.eda smoke --out reports/tmp/eda   # sentetik uçtan uca deneme (CI)
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
import yaml

from src.data.schema import CYCLES, CellBundle, QualityFlag
from src.splits import REPO_ROOT, SPLITS_DIR, DataAccessGuard, ProtocolError, SplitManifest, load_manifest
from src.targets import TargetConfig, build_labels, valid_label_cycles

CONFIG_FILE = REPO_ROOT / "configs" / "eda.yaml"
TARGETS_FILE = REPO_ROOT / "configs" / "targets.yaml"
OUT_DIR = REPO_ROOT / "reports" / "eda"

#: Kapsam görünümünün okuyabildiği döngü sütunları (kapasite ve etiketler bilerek yok).
INPUT_CYCLE_COLUMNS = (
    "start_time_utc", "test_time_s", "charge_time_s", "discharge_time_s", "discharge_current_A",
    "temperature_mean_C", "temperature_max_C", "ambient_temperature_C",
)
TIMESERIES_SIGNALS = ("voltage_V", "current_A", "temperature_C")
ALLOWED_DECISION_BASES = ("source_development", "metadata", "documentation")

# Sabit renk ataması: renk veri setini izler, sırasını değil (doğrulanmış kategorik palet).
DATASET_COLORS = {"nasa": "#2a78d6", "calce": "#eb6834", "severson": "#1baf7a", "synthetic": "#eda100"}
DATASET_ORDER = ("nasa", "calce", "severson", "synthetic")


class EdaError(RuntimeError):
    pass


# --------------------------------------------------------------------------- yapılandırma


@dataclass(frozen=True)
class QualityThresholds:
    min_valid_cycles: int = 20
    max_missing_capacity_frac: float = 0.10
    max_flagged_cycle_frac: float = 0.20
    sampling_gap_factor: float = 10.0

    @classmethod
    def from_dict(cls, d: dict) -> "QualityThresholds":
        unknown = set(d) - set(cls.__dataclass_fields__)
        if unknown:
            raise EdaError(f"bilinmeyen kalite eşiği: {sorted(unknown)}")
        return cls(**d)


@dataclass
class EdaConfig:
    quality: QualityThresholds = field(default_factory=QualityThresholds)
    families: tuple[str, ...] = ("cross_domain_zero_shot", "cross_domain_mit_source", "author_reference")
    fold: int = 0
    decisions: list[dict] = field(default_factory=list)
    exclusion_policy: str = "report_only"
    source_hash: str = ""

    @classmethod
    def load(cls, path: str | Path = CONFIG_FILE) -> "EdaConfig":
        text = Path(path).read_text(encoding="utf-8")
        d = yaml.safe_load(text) or {}
        cfg = cls(
            quality=QualityThresholds.from_dict(d.get("quality", {})),
            families=tuple(d.get("families", cls.families)),
            fold=int(d.get("fold", 0)),
            decisions=list(d.get("decisions", [])),
            exclusion_policy=d.get("exclusion_policy", "report_only"),
            source_hash=hashlib.sha256(text.encode()).hexdigest()[:16],
        )
        cfg.check()
        return cfg

    def check(self) -> None:
        if self.exclusion_policy != "report_only":
            raise EdaError("EDA yalnız raporlar (exclusion_policy: report_only); hücre eleme EDA'da yapılmaz")
        seen = set()
        for d in self.decisions:
            missing = {"id", "decision", "rationale", "based_on"} - set(d)
            if missing:
                raise EdaError(f"karar kaydı eksik alan içeriyor: {d.get('id', '?')} {sorted(missing)}")
            if d["based_on"] not in ALLOWED_DECISION_BASES:
                raise EdaError(f"{d['id']}: dayanak {d['based_on']!r} kabul edilmez; izinli: {ALLOWED_DECISION_BASES}. "
                               "Test verisine veya hedef etiketlerine dayanan karar EDA'da alınamaz.")
            if d["id"] in seen:
                raise EdaError(f"yinelenen karar kimliği {d['id']}")
            seen.add(d["id"])


def primary_target_config(path: str | Path = TARGETS_FILE) -> TargetConfig:
    return TargetConfig.from_dict(yaml.safe_load(Path(path).read_text(encoding="utf-8"))["primary"])


# --------------------------------------------------------------------------- yardımcılar


def concat_bundles(bundles: Iterable[CellBundle]) -> CellBundle:
    bundles = list(bundles)
    if not bundles:
        raise EdaError("analiz için veri yok")

    def cat(name: str) -> pd.DataFrame | None:
        parts = [getattr(b, name) for b in bundles if getattr(b, name) is not None]
        return pd.concat(parts, ignore_index=True) if parts else None

    return CellBundle(cells=cat("cells"), cycles=cat("cycles"), timeseries=cat("timeseries"), resistance=cat("resistance"))


def _ordered(datasets: Iterable[str]) -> list[str]:
    ds = set(datasets)
    return [d for d in DATASET_ORDER if d in ds] + sorted(ds - set(DATASET_ORDER))


def _fmt(v: Any) -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return ""
    if isinstance(v, (float, np.floating)):
        return f"{v:.4g}"
    return str(v).replace("|", "\\|").replace("\n", " ")


def to_markdown(df: pd.DataFrame) -> str:
    if df.empty:
        return "_(boş)_"
    head = "| " + " | ".join(map(str, df.columns)) + " |"
    sep = "|" + "|".join("---" for _ in df.columns) + "|"
    rows = ["| " + " | ".join(_fmt(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join([head, sep, *rows])


def _write_table(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path.with_suffix(".csv"), index=False)
    path.with_suffix(".md").write_text(to_markdown(df) + "\n", encoding="utf-8")


def _values(s: pd.Series) -> str:
    v = sorted({_fmt(x) for x in s.dropna()})
    return ";".join(v) if v else "bilinmiyor"


# --------------------------------------------------------------------------- 1) etiketsiz kapsam


def sampling_intervals(timeseries: pd.DataFrame | None, gap_factor: float) -> pd.DataFrame:
    """Veri seti başına döngü içi örnekleme aralığı (medyan, p95) ve büyük boşluk sayısı."""
    cols = ["dataset_id", "has_timeseries", "sampling_median_s", "sampling_p95_s", "large_gaps"]
    if timeseries is None or timeseries.empty:
        return pd.DataFrame(columns=cols)
    ts = timeseries.sort_values(["dataset_id", "cell_id", "cycle_index", "sample_index"])
    dt = ts.groupby(["dataset_id", "cell_id", "cycle_index"], sort=False)["elapsed_time_s"].diff()
    rows = []
    for ds, d in dt.groupby(ts["dataset_id"]):
        d = d.dropna()
        d = d[d > 0]
        med = float(d.median()) if len(d) else np.nan
        rows.append(dict(dataset_id=ds, has_timeseries=True, sampling_median_s=med,
                         sampling_p95_s=float(d.quantile(0.95)) if len(d) else np.nan,
                         large_gaps=int((d > gap_factor * med).sum()) if len(d) else 0))
    return pd.DataFrame(rows, columns=cols)


def coverage_table(bundle: CellBundle, thresholds: QualityThresholds = QualityThresholds()) -> pd.DataFrame:
    """Veri seti başına etiketsiz kapsam. Kapasite sütunları okunmaz."""
    cyc = bundle.cycles[["dataset_id", "cell_id", *INPUT_CYCLE_COLUMNS]]
    rows = []
    for ds in _ordered(bundle.cells["dataset_id"]):
        cells = bundle.cells[bundle.cells.dataset_id == ds]
        c = cyc[cyc.dataset_id == ds]
        row: dict[str, Any] = dict(dataset_id=ds, cells=len(cells), cycles=len(c))
        for col in INPUT_CYCLE_COLUMNS:
            row[f"avail_{col}"] = float(c[col].notna().mean()) if len(c) else 0.0
        if bundle.timeseries is not None:
            ts = bundle.timeseries[bundle.timeseries.dataset_id == ds]
            for sig in TIMESERIES_SIGNALS:
                row[f"avail_ts_{sig}"] = float(ts[sig].notna().mean()) if len(ts) else 0.0
        res = bundle.resistance
        row["resistance_methods"] = _values(res.loc[res.dataset_id == ds, "method"]) if res is not None else "yok"
        if row["resistance_methods"] == "bilinmiyor":
            row["resistance_methods"] = "yok"
        row["ambient_C_min"] = cells["ambient_temperature_C"].min()
        row["ambient_C_max"] = cells["ambient_temperature_C"].max()
        row["cell_temp_mean_C_p05"] = c["temperature_mean_C"].quantile(0.05) if c["temperature_mean_C"].notna().any() else np.nan
        row["cell_temp_mean_C_p95"] = c["temperature_mean_C"].quantile(0.95) if c["temperature_mean_C"].notna().any() else np.nan
        dis = c["discharge_current_A"].dropna()
        row["discharge_current_A_median"] = float(dis.median()) if len(dis) else np.nan
        row["protocols"] = cells["protocol"].nunique()
        rows.append(row)
    out = pd.DataFrame(rows)
    samp = sampling_intervals(bundle.timeseries, thresholds.sampling_gap_factor)
    out = out.merge(samp, on="dataset_id", how="left")
    out["has_timeseries"] = out["has_timeseries"].astype("boolean").fillna(False).astype(bool)
    return out


CONFOUNDERS = {
    "chemistry": "Katot kimyası",
    "form_factor": "Hücre biçimi",
    "nominal_capacity_Ah": "Nominal kapasite (Ah)",
    "manufacturer_model": "Üretici / model",
    "ambient_temperature_C": "Ortam sıcaklığı (°C)",
    "charge_regime": "Şarj rejimi",
    "discharge_regime": "Deşarj rejimi",
}


def _regimes(protocol: pd.Series) -> pd.DataFrame:
    """protocol metninden şarj ve deşarj rejimini ayırır ('fastcharge:…;discharge_4C…' veya 'cc_discharge_1C')."""
    charge, discharge = [], []
    for p in protocol.fillna(""):
        parts = [x for x in str(p).split(";") if x]
        ch = [x for x in parts if "charge" in x and "discharge" not in x]
        dis = [x for x in parts if "discharge" in x]
        charge.append(ch[0] if ch else "belirtilmemiş")
        discharge.append(dis[0] if dis else "belirtilmemiş")
    return pd.DataFrame({"charge_regime": charge, "discharge_regime": discharge}, index=protocol.index)


def confounding_table(cells: pd.DataFrame) -> pd.DataFrame:
    """Her etkenin veri setleri arasında ve içinde değişip değişmediğini gösterir.

    Bir etken her veri setinde sabit ama veri setleri arasında farklıysa, etkisi veri seti kimliğinden
    (ve onunla birlikte değişen diğer etkenlerden) ayrıştırılamaz.
    """
    c = pd.concat([cells, _regimes(cells["protocol"])], axis=1)
    datasets = _ordered(c["dataset_id"])
    rows = []
    for col, label in CONFOUNDERS.items():
        per = {ds: c.loc[c.dataset_id == ds, col] for ds in datasets}
        within = {ds: s.dropna().nunique() > 1 for ds, s in per.items()}
        known = {ds: s.dropna().nunique() >= 1 for ds, s in per.items()}
        distinct = {_values(s) for s in per.values()}
        if not all(known.values()):
            verdict = "bazı veri setlerinde bilinmiyor; karşılaştırılamaz"
        elif len(distinct) == 1 and not any(within.values()):
            verdict = "tüm veri setlerinde aynı (fark açıklamaz)"
        elif not any(within.values()):
            verdict = "veri seti içinde sabit, veri setleri arasında farklı → veri setiyle tamamen karışık"
        elif all(within.values()):
            verdict = "her veri setinde değişiyor → veri seti içinde incelenebilir"
        else:
            verdict = "yalnız " + ", ".join(ds for ds, w in within.items() if w) + " içinde değişiyor → kısmen ayrıştırılabilir"
        rows.append({"factor": label, **{ds: _values(s) for ds, s in per.items()}, "verdict": verdict})
    return pd.DataFrame(rows, columns=["factor", *datasets, "verdict"])


# --------------------------------------------------------------------------- 2) geliştirme görünümü


@dataclass
class DevelopmentView:
    """Bir senaryonun kaynak eğitim + doğrulama hücreleri ve bunlardan türetilen etiketler."""

    manifest: SplitManifest
    fold: int
    bundle: CellBundle
    roles: pd.DataFrame  # dataset_id, cell_id, role
    cell_labels: pd.DataFrame
    cycle_labels: pd.DataFrame
    access_log: list[str]
    missing_cells: list[str] = field(default_factory=list)  # split'te olup yüklenen veride bulunmayan hücreler


def _strip_key(df: pd.DataFrame | None) -> pd.DataFrame | None:
    return None if df is None else df.drop(columns=["cell_key"], errors="ignore")


def development_view(bundle: CellBundle, manifest: SplitManifest, fold: int = 0,
                     target_cfg: TargetConfig = TargetConfig()) -> DevelopmentView:
    """Yalnız train ve validation rolleri okunur; test hücreleri bu nesneye hiç girmez."""
    guard = DataAccessGuard(manifest, fold)
    parts = {}
    for name in ("cells", "cycles", "resistance"):
        df = getattr(bundle, name)
        if df is None:
            parts[name] = None
            continue
        tr = guard.train(df)
        va = guard.validation(df)
        parts[name] = _strip_key(pd.concat([tr, va], ignore_index=True))
        if name == "cells":
            roles = pd.concat([tr.assign(role="train"), va.assign(role="validation")], ignore_index=True)[
                ["dataset_id", "cell_id", "role"]]
    if "test" in guard.log:  # savunma: bu fonksiyon test rolünü asla istememeli
        raise ProtocolError("EDA test rolüne erişti")
    dev = CellBundle(cells=parts["cells"], cycles=parts["cycles"], timeseries=None, resistance=parts["resistance"])
    outside = set(dev.cells["dataset_id"]) - set(manifest.sources)
    if outside:
        raise ProtocolError(f"geliştirme görünümünde kaynak dışı veri seti: {sorted(outside)}")
    expected = set(guard.fold.train) | set(guard.fold.validation)
    missing = sorted(expected - set(dev.cells["dataset_id"] + "/" + dev.cells["cell_id"]))
    cell_labels, cycle_labels = build_labels(dev, target_cfg)
    return DevelopmentView(manifest, fold, dev, roles, cell_labels, cycle_labels, list(guard.log), missing)


def label_summary(view: DevelopmentView) -> pd.DataFrame:
    """Veri seti ve rol başına ömür, döngü sayısı, başlangıç kapasitesi ve protokol özeti."""
    cl = view.cell_labels.merge(view.roles, on=["dataset_id", "cell_id"], how="left")
    cyc = view.bundle.cycles
    v = cyc[valid_label_cycles(cyc)].sort_values(["dataset_id", "cell_id", "cycle_index"])
    first = v.groupby(["dataset_id", "cell_id"])["discharge_capacity_Ah"].first().rename("q_first_Ah").reset_index()
    nominal = view.bundle.cells[["dataset_id", "cell_id", "nominal_capacity_Ah", "protocol"]]
    cl = cl.merge(first, on=["dataset_id", "cell_id"], how="left").merge(nominal, on=["dataset_id", "cell_id"], how="left")
    cl["initial_soh_pct"] = 100 * cl["q_first_Ah"] / cl["nominal_capacity_Ah"]
    rows = []
    for (ds, role), g in cl.groupby(["dataset_id", "role"], sort=False):
        eol = g.loc[g.eol_observed, "eol_cycle"].astype(float)
        rows.append(dict(
            dataset_id=ds, role=role, cells=len(g), eol_observed=int(g.eol_observed.sum()), censored=int(g.censored.sum()),
            label_excluded=int(g.exclusion_reason.isin(["missing_reference", "no_valid_cycles"]).sum()),
            eol_median=eol.median() if len(eol) else np.nan, eol_q1=eol.quantile(0.25) if len(eol) else np.nan,
            eol_q3=eol.quantile(0.75) if len(eol) else np.nan, eol_min=eol.min() if len(eol) else np.nan,
            eol_max=eol.max() if len(eol) else np.nan,
            valid_cycles_median=float(g.n_valid_cycles.median()),
            initial_soh_pct_median=float(g.initial_soh_pct.median()) if g.initial_soh_pct.notna().any() else np.nan,
            protocols=int(g.protocol.nunique()),
        ))
    out = pd.DataFrame(rows)
    order = {d: i for i, d in enumerate(_ordered(out.dataset_id))} if len(out) else {}
    return out.sort_values(["dataset_id", "role"], key=lambda s: s.map(order) if s.name == "dataset_id" else s,
                           ignore_index=True) if len(out) else out


def protocol_table(view: DevelopmentView) -> pd.DataFrame:
    c = view.bundle.cells.merge(view.roles, on=["dataset_id", "cell_id"])
    return (c.groupby(["dataset_id", "protocol"]).size().rename("cells").reset_index()
            .sort_values(["dataset_id", "cells"], ascending=[True, False], ignore_index=True))


def quality_table(cycles: pd.DataFrame) -> pd.DataFrame:
    """Veri seti başına döngü kalitesi: bayrak sayıları ve sütun eksiklik oranları."""
    rows = []
    for ds in _ordered(cycles["dataset_id"]):
        c = cycles[cycles.dataset_id == ds]
        flags = c["quality_flag"].astype(int)
        row: dict[str, Any] = dict(dataset_id=ds, cells=c["cell_id"].nunique(), cycles=len(c),
                                   cycles_flag_free=int((flags == 0).sum()),
                                   valid_label_cycles=int(valid_label_cycles(c).sum()))
        for f in QualityFlag:
            if f.value:
                row[f"flag_{f.name}"] = int(((flags & int(f)) != 0).sum())
        for col in CYCLES.column_names:
            if col not in ("dataset_id", "cell_id", "cycle_index", "source_cycle_id", "cycle_type", "quality_flag"):
                row[f"missing_{col}"] = float(c[col].isna().mean())
        rows.append(row)
    return pd.DataFrame(rows)


def cell_quality(view: DevelopmentView, thresholds: QualityThresholds) -> pd.DataFrame:
    """Hücre başına kalite ölçüleri ve önceden belirlenmiş eşiklere göre uyarılar (hücre dışlanmaz)."""
    cyc = view.bundle.cycles
    valid = valid_label_cycles(cyc)
    rows = []
    for (ds, cell), g in cyc.groupby(["dataset_id", "cell_id"], sort=False):
        n = len(g)
        nv = int(valid.loc[g.index].sum())
        miss = float(g["discharge_capacity_Ah"].isna().mean())
        flagged = float((g["quality_flag"].astype(int) != 0).mean())
        warn = []
        if nv < thresholds.min_valid_cycles:
            warn.append(f"geçerli döngü {nv} < {thresholds.min_valid_cycles}")
        if miss > thresholds.max_missing_capacity_frac:
            warn.append(f"eksik kapasite oranı {miss:.2f} > {thresholds.max_missing_capacity_frac}")
        if flagged > thresholds.max_flagged_cycle_frac:
            warn.append(f"bayraklı döngü oranı {flagged:.2f} > {thresholds.max_flagged_cycle_frac}")
        rows.append(dict(dataset_id=ds, cell_id=cell, cycles=n, valid_label_cycles=nv, missing_capacity_frac=miss,
                         flagged_cycle_frac=flagged, warnings="; ".join(warn), action="rapor edildi, dışlanmadı" if warn else ""))
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- dışlama kaydı

EXCLUSION_COLUMNS = ["dataset_id", "stage", "level", "record", "reason", "action"]


def adapter_exclusions(adapter: Any) -> pd.DataFrame:
    """Bir adaptörün raporladığı dışlama ve düşürmeleri tek biçimde toplar (etiket okunmaz)."""
    ds = getattr(adapter, "dataset_id", "")
    rows: list[dict] = []
    add = lambda level, record, reason, action: rows.append(  # noqa: E731
        dict(dataset_id=ds, stage="adapter", level=level, record=str(record), reason=reason, action=action))
    manifest = getattr(adapter, "cell_manifest", None)
    if isinstance(manifest, pd.DataFrame) and "status" in manifest:
        for r in manifest[manifest["status"] == "excluded"].itertuples():
            add("cell", f"{r.canonical_cell_id} ({r.segments})", r.reason, "hücre analize alınmadı")
    for cell, why in (getattr(adapter, "excluded_cells", None) or {}).items():
        add("cell", cell, why, "hücre okunamadı; analize alınmadı")
    qc = getattr(adapter, "qc", None)
    items = qc.items() if isinstance(qc, dict) else []
    for cell, q in items:
        for f in getattr(q, "files_excluded", []):
            add("file", f"{cell}:{f['file']}", f["reason"], "dosya okunmadı")
        for k in getattr(q, "overlapping_cycles_dropped", []):
            add("cycle", f"{cell}:{k}", "zaman çakışması", "döngü düşürüldü")
        for k in getattr(q, "impedance_dropped", []):
            add("measurement", f"{cell}:kayıt {k}", "ilk deşarjdan önceki empedans", "ölçüm düşürüldü")
        for k in getattr(q, "impedance_invalid", []):
            add("measurement", f"{cell}:kayıt {k}", "geçersiz Re/Rct", "ölçüm düşürüldü")
        for k in getattr(q, "timeseries_excluded", []):
            add("timeseries_cycle", f"{cell}:{k}", "zaman serisi doğrulamayı geçmedi", "zaman serisi alınmadı, döngü özeti kaldı")
        for k in getattr(q, "invalid_capacity", []):
            add("cycle_value", f"{cell}:{k}", "geçersiz kapasite", "değer null + MISSING_MEASUREMENT")
    return pd.DataFrame(rows, columns=EXCLUSION_COLUMNS)


def label_exclusions(view: DevelopmentView) -> pd.DataFrame:
    """Hedef katmanında (#8) etiketten çıkarılan hücreler ve bayraklı döngüler (yalnız geliştirme hücreleri)."""
    rows = []
    for r in view.cell_labels.itertuples():
        if r.exclusion_reason in ("missing_reference", "no_valid_cycles"):
            rows.append(dict(dataset_id=r.dataset_id, stage="target", level="cell", record=r.cell_id,
                             reason=r.exclusion_reason, action="etiket üretilmedi"))
    cyc = view.bundle.cycles
    bad = cyc[~valid_label_cycles(cyc) & cyc["cycle_type"].isin(["cycle", "discharge"])]
    for (ds, cell), g in bad.groupby(["dataset_id", "cell_id"], sort=False):
        names = sorted({f.name for v in g["quality_flag"].astype(int) for f in QualityFlag if f.value and v & int(f)})
        reason = ",".join(names) if names else "kapasite yok"
        rows.append(dict(dataset_id=ds, stage="target", level="cycles", record=f"{cell} ({len(g)} döngü)",
                         reason=reason, action="SOH/RUL etiketinde kullanılmadı"))
    return pd.DataFrame(rows, columns=EXCLUSION_COLUMNS)


# --------------------------------------------------------------------------- grafikler


def _plt():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.axisbelow": True,
                         "grid.color": "#e4e3dd", "grid.linewidth": 0.6, "axes.edgecolor": "#8a8980",
                         "font.size": 9, "axes.titlesize": 10, "legend.frameon": False})
    return plt


def _color(ds: str) -> str:
    return DATASET_COLORS.get(ds, "#6b6a63")


def plot_development(view: DevelopmentView, out: Path) -> list[Path]:
    plt = _plt()
    files = []
    cl, yl = view.cell_labels, view.cycle_labels
    datasets = _ordered(view.bundle.cells["dataset_id"])

    # 1) SOH eğrileri
    fig, ax = plt.subplots(figsize=(7, 4))
    for ds in datasets:
        d = yl[yl.dataset_id == ds]
        for i, (_, g) in enumerate(d.groupby("cell_id")):
            ax.plot(g.label_cycle, g.soh_pct, color=_color(ds), lw=1.2, alpha=0.7, label=ds if i == 0 else None)
    thr = float(cl["eol_threshold_pct"].iloc[0]) if len(cl) else 80.0
    ax.axhline(thr, color="#3d3c36", lw=1, ls="--")
    ax.annotate(f"EOL eşiği %{thr:g}", (1, thr), xycoords=("axes fraction", "data"), xytext=(-4, 4),
                textcoords="offset points", ha="right", color="#3d3c36")
    ax.set(xlabel="Geçerli döngü (label_cycle)", ylabel="SOH (%)", title="SOH eğrileri — yalnız kaynak eğitim + doğrulama")
    ax.legend(loc="lower left")
    files.append(_save(fig, out / "soh_curves.png"))

    # 2) Ömür dağılımı (gözlenen EOL) + sansürlü hücreler ayrı
    fig, ax = plt.subplots(figsize=(7, 3.4))
    rows = []
    for i, ds in enumerate(datasets):
        d = cl[cl.dataset_id == ds]
        obs = d.loc[d.eol_observed, "eol_cycle"].astype(float)
        cen = d.loc[d.censored, "last_valid_cycle"].astype(float)
        ax.scatter(obs, np.full(len(obs), i), s=36, color=_color(ds), edgecolor="white", linewidth=1.5, zorder=3,
                   label=f"{ds}: EOL gözlendi (n={len(obs)})")
        ax.scatter(cen, np.full(len(cen), i + 0.18), s=36, marker=">", facecolor="white", edgecolor=_color(ds),
                   linewidth=1.5, zorder=3, label=f"{ds}: sansürlü, en az (n={len(cen)})")
        rows.append(ds)
    ax.set_yticks([i + 0.09 for i in range(len(rows))], rows)
    ax.set_ylim(-0.5, len(rows) - 0.3)
    ax.set(xlabel="Döngü", title="Ömür (EOL) — dolu: gözlendi, boş ok: sansürlü (alt sınır)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.25), ncol=2, fontsize=8)
    files.append(_save(fig, out / "eol_distribution.png"))

    # 3) Döngü sayısı ve başlangıç kapasitesi (iki ayrı grafik; tek eksen kuralı)
    cyc = view.bundle.cycles
    v = cyc[valid_label_cycles(cyc)].sort_values(["dataset_id", "cell_id", "cycle_index"])
    first = v.groupby(["dataset_id", "cell_id"])["discharge_capacity_Ah"].first()
    nom = view.bundle.cells.set_index(["dataset_id", "cell_id"])["nominal_capacity_Ah"]
    init = (100 * first / nom.reindex(first.index)).rename("initial_soh_pct").reset_index()
    for col, data, label, fname in (
        ("n_valid_cycles", cl, "Geçerli döngü sayısı", "cycle_counts.png"),
        ("initial_soh_pct", init, "İlk geçerli döngüde kapasite / nominal (%)", "initial_capacity.png"),
    ):
        fig, ax = plt.subplots(figsize=(6, 3))
        for i, ds in enumerate(datasets):
            x = data.loc[data.dataset_id == ds, col].astype(float).dropna()
            jitter = (np.arange(len(x)) % 7 - 3) * 0.04
            ax.scatter(x, i + jitter, s=30, color=_color(ds), edgecolor="white", linewidth=1.5, zorder=3)
            if len(x):
                ax.plot([x.median()] * 2, [i - 0.3, i + 0.3], color="#3d3c36", lw=2)
        ax.set_yticks(range(len(datasets)), datasets)
        ax.set(xlabel=label, title=f"{label} — çizgi: medyan")
        files.append(_save(fig, out / fname))

    # 4) Protokol sayıları
    pt = protocol_table(view)
    fig, ax = plt.subplots(figsize=(7, max(2.0, 0.28 * len(pt) + 1)))
    labels = [f"{r.dataset_id} · {str(r.protocol)[:48]}" for r in pt.itertuples()]
    ax.barh(range(len(pt)), pt.cells, color=[_color(d) for d in pt.dataset_id], height=0.7)
    for i, n in enumerate(pt.cells):
        ax.annotate(str(n), (n, i), xytext=(3, 0), textcoords="offset points", va="center")
    ax.set_yticks(range(len(pt)), labels, fontsize=7)
    ax.invert_yaxis()
    ax.set(xlabel="Hücre sayısı", title="Protokollere göre hücre sayısı")
    files.append(_save(fig, out / "protocols.png"))
    return files


def plot_coverage(cov: pd.DataFrame, out: Path) -> Path:
    plt = _plt()
    cols = [c for c in cov.columns if c.startswith("avail_")]
    m = cov[cols].to_numpy(float)
    fig, ax = plt.subplots(figsize=(max(6, 0.55 * len(cols) + 2), 0.5 * len(cov) + 1.8))
    im = ax.imshow(m, cmap="Blues", vmin=0, vmax=1, aspect="auto")
    for i in range(m.shape[0]):
        for j in range(m.shape[1]):
            ax.text(j, i, f"{m[i, j]:.0%}", ha="center", va="center", fontsize=7,
                    color="white" if m[i, j] > 0.6 else "#1f1e1b")
    ax.set_xticks(range(len(cols)), [c.removeprefix("avail_") for c in cols], rotation=40, ha="right", fontsize=7)
    ax.set_yticks(range(len(cov)), cov.dataset_id)
    ax.grid(False)
    ax.set_title("Sensör / alan bulunma oranı (etiketsiz)")
    fig.colorbar(im, ax=ax, fraction=0.03, format=lambda x, _: f"{x:.0%}")
    return _save(fig, out / "coverage.png")


def _save(fig, path: Path) -> Path:
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    import matplotlib.pyplot as plt

    plt.close(fig)
    return path


# --------------------------------------------------------------------------- karar kaydı


def decision_record(view: DevelopmentView, cfg: EdaConfig, target_cfg: TargetConfig) -> dict:
    if any(r not in ("train", "validation") for r in view.access_log):
        raise ProtocolError(f"EDA erişim günlüğünde izin verilmeyen rol: {view.access_log}")
    return {
        "scenario": view.manifest.name,
        "family": view.manifest.family,
        "split_id": view.manifest.content_hash(),
        "fold": view.fold,
        "sources": view.manifest.sources,
        "target": view.manifest.target,
        "generated_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "eda_config_hash": cfg.source_hash,
        "target_config": asdict(target_cfg),
        "quality_thresholds": asdict(cfg.quality),
        "exclusion_policy": cfg.exclusion_policy,
        "access_log": view.access_log,
        "test_accessed": False,
        "target_labels_read": False,
        "cells_by_role": view.roles.groupby("role").size().to_dict(),
        "split_cells_missing_in_data": view.missing_cells,
        "decisions": cfg.decisions,
    }


def _decisions_md(rec: dict) -> str:
    lines = [
        f"# Karar kaydı — {rec['scenario']}",
        "",
        f"- Split: `{rec['scenario']}` (`{rec['split_id']}`), fold {rec['fold']}; kaynak: {', '.join(rec['sources'])}; hedef: {rec['target']}",
        f"- Oluşturma (UTC): {rec['generated_utc']}; `configs/eda.yaml` özeti: `{rec['eda_config_hash']}`",
        f"- Erişim günlüğü: {', '.join(rec['access_log'])}. **Test rolü açılmadı; hedef veri setinin etiketleri okunmadı.**",
        f"- Kullanılan hücreler: {rec['cells_by_role']}",
        f"- Dışlama politikası: `{rec['exclusion_policy']}` — EDA hiçbir hücreyi dışlamaz.",
        "- Kalite eşikleri (önceden belirlenmiş): " + ", ".join(f"{k}={v}" for k, v in rec["quality_thresholds"].items()),
        "",
        "| Kimlik | Tarih | Karar | Gerekçe | Dayanak |",
        "|---|---|---|---|---|",
    ]
    for d in rec["decisions"]:
        lines.append(f"| {d['id']} | {d.get('date', '')} | {d['decision']} | {d['rationale']} | {d['based_on']} |")
    if rec["split_cells_missing_in_data"]:
        lines += ["", f"> Split'te olup yüklenen veride bulunmayan hücreler: {rec['split_cells_missing_in_data']}"]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- akış


@dataclass
class EdaResult:
    out_dir: Path
    scenarios: list[str]
    files: list[Path]


def run_eda(bundle: CellBundle, manifests: list[SplitManifest], out_dir: str | Path = OUT_DIR,
            cfg: EdaConfig | None = None, target_cfg: TargetConfig | None = None,
            adapter_exclusion_frames: Iterable[pd.DataFrame] = (), title_note: str = "") -> EdaResult:
    cfg = cfg or EdaConfig.load()
    target_cfg = target_cfg or primary_target_config()
    out = Path(out_dir)
    files: list[Path] = []

    # 1) etiketsiz kapsam
    cov_dir = out / "coverage"
    cov_dir.mkdir(parents=True, exist_ok=True)
    cov = coverage_table(bundle, cfg.quality)
    conf = confounding_table(bundle.cells)
    _write_table(cov, cov_dir / "coverage")
    _write_table(conf, cov_dir / "confounding")
    files += [plot_coverage(cov, cov_dir)]
    adapter_ex = pd.concat([pd.DataFrame(columns=EXCLUSION_COLUMNS), *adapter_exclusion_frames], ignore_index=True)
    _write_table(adapter_ex, cov_dir / "adapter_exclusions")

    # 2) senaryolar
    loaded = set(bundle.cells["dataset_id"])
    done, skipped = [], []
    for m in manifests:
        if m.family not in cfg.families:
            continue
        if not set(m.sources) <= loaded:
            skipped.append((m.name, f"kaynak verisi yüklenmedi: {sorted(set(m.sources) - loaded)}"))
            continue
        view = development_view(bundle, m, cfg.fold, target_cfg)
        d = out / m.name
        d.mkdir(parents=True, exist_ok=True)
        _write_table(label_summary(view), d / "summary")
        _write_table(protocol_table(view), d / "protocols")
        _write_table(quality_table(view.bundle.cycles), d / "quality")
        cq = cell_quality(view, cfg.quality)
        _write_table(cq, d / "cell_quality")
        ex = pd.concat([adapter_ex[adapter_ex.dataset_id.isin(m.sources)], label_exclusions(view)], ignore_index=True)
        _write_table(ex, d / "exclusions")
        files += plot_development(view, d)
        rec = decision_record(view, cfg, target_cfg)
        (d / "decisions.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        (d / "decisions.md").write_text(_decisions_md(rec), encoding="utf-8")
        done.append(m.name)

    _write_index(out, cov, conf, done, skipped, title_note)
    return EdaResult(out, done, files)


def _write_index(out: Path, cov: pd.DataFrame, conf: pd.DataFrame, done: list[str], skipped: list[tuple[str, str]], note: str) -> None:
    lines = ["# Keşifsel analiz (#10)", ""]
    if note:
        lines += [f"> {note}", ""]
    lines += [
        "Etikete dayalı tüm tablolar ve grafikler yalnız senaryonun **kaynak eğitim + doğrulama** hücrelerinden üretilir; "
        "test hücreleri kapalıdır. Kapsam tabloları etiketsizdir. Yöntem: `docs/eda.md`.",
        "",
        "## Kapsam (etiketsiz)",
        "",
        "- [coverage.md](coverage/coverage.md), [coverage.png](coverage/coverage.png)",
        "- [confounding.md](coverage/confounding.md) — kimya, biçim, sıcaklık ve rejimlerin veri setiyle birlikte değişimi",
        "- [adapter_exclusions.md](coverage/adapter_exclusions.md) — adaptör katmanındaki dışlamalar ve gerekçeleri",
        "",
        "### Karışıklık özeti",
        "",
        to_markdown(conf),
        "",
        "## Senaryolar",
        "",
    ]
    for name in done:
        lines.append(f"- **{name}**: [özet]({name}/summary.md) · [kalite]({name}/quality.md) · "
                     f"[hücre kalitesi]({name}/cell_quality.md) · [dışlamalar]({name}/exclusions.md) · [kararlar]({name}/decisions.md)")
    for name, why in skipped:
        lines.append(f"- {name}: atlandı ({why})")
    if not done and not skipped:
        lines.append("_(analiz edilecek senaryo yok)_")
    (out / "index.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- veri yükleme ve CLI


def ready_manifests(splits_dir: str | Path = SPLITS_DIR) -> list[SplitManifest]:
    index = pd.read_csv(Path(splits_dir) / "index.csv")
    return [load_manifest(n, splits_dir) for n in index.loc[index.status == "ready", "name"]]


def load_available(data_root: str | Path | None, datasets: list[str], include_timeseries: bool) -> tuple[CellBundle, list[pd.DataFrame], list[str]]:
    from src.data.adapters.calce import CalceAdapter
    from src.data.adapters.nasa import NasaAdapter
    from src.data.adapters.severson import SeversonAdapter

    classes = {"nasa": NasaAdapter, "calce": CalceAdapter, "severson": SeversonAdapter}
    bundles, excl, notes = [], [], []
    for ds in datasets:
        if ds == "nasa":  # analiz tüm 34 hücreyi kullanır; README dışı protokoller veriden çıkarılır ve not edilir
            from src.splits import cells_from_manifest

            ad = classes[ds](data_root, cells=cells_from_manifest()["nasa"], allow_unverified=True, allow_partial=True)
        else:
            ad = classes[ds](data_root)
        try:
            bundles.append(ad.load(include_timeseries=include_timeseries))
        except (FileNotFoundError, OSError) as e:
            notes.append(f"{ds}: yüklenemedi ({e}); önce `python -m src.data.acquire download --dataset {ds}`")
            continue
        except Exception as e:  # bir veri setindeki biçim hatası diğerlerinin analizini durdurmaz; gerekçe günlükte
            notes.append(f"{ds}: okunamadı ({type(e).__name__}: {str(e)[:500]})")
            continue
        excl.append(adapter_exclusions(ad))
    if not bundles:
        raise EdaError("hiçbir veri seti yüklenemedi:\n" + "\n".join(notes))
    return concat_bundles(bundles), excl, notes


def smoke_inputs(seed: int = 0) -> tuple[CellBundle, list[SplitManifest]]:
    """Sentetik kaynak + sahte hedef: yalnız akışı ve test kilidini sınamak için."""
    from src.data.adapters.synthetic import SyntheticAdapter
    from src.splits import cross_domain_split

    src = SyntheticAdapter(n_cells=8, max_cycles=160, seed=seed).load()
    tgt = SyntheticAdapter(n_cells=4, max_cycles=160, seed=seed + 1).load()
    for name in ("cells", "cycles", "resistance"):
        df = getattr(tgt, name)
        if df is not None:
            df["dataset_id"] = "calce"
            df["cell_id"] = "SMOKE_" + df["cell_id"]
    tgt.cells["notes"] = "Sentetik smoke hedefi; gerçek CALCE verisi değildir"
    bundle = concat_bundles([src, tgt])
    m = cross_domain_split({"synthetic": src.cells.cell_id}, "calce", tgt.cells.cell_id, seed=seed)
    return bundle, [m]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m src.analysis.eda")
    p.add_argument("command", choices=["run", "smoke"])
    p.add_argument("--datasets", nargs="+", default=["nasa", "calce", "severson"])
    p.add_argument("--data-root", default=None)
    p.add_argument("--timeseries", action="store_true", help="örnekleme aralığı için zaman serisini de yükle (yavaş)")
    p.add_argument("--out", default=None)
    p.add_argument("--config", default=str(CONFIG_FILE))
    a = p.parse_args(argv)
    cfg = EdaConfig.load(a.config)
    if a.command == "smoke":
        bundle, manifests = smoke_inputs()
        res = run_eda(bundle, manifests, a.out or REPO_ROOT / "reports" / "tmp" / "eda", cfg,
                      title_note="SENTETİK SMOKE ÇIKTISI — bilimsel sonuç değildir.")
    else:
        bundle, excl, notes = load_available(a.data_root, a.datasets, a.timeseries)
        for n in notes:
            print(n)
        res = run_eda(bundle, ready_manifests(), a.out or OUT_DIR, cfg, adapter_exclusion_frames=excl)
    print(f"{len(res.scenarios)} senaryo, {len(res.files)} grafik → {res.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
