"""Hata analizi, hücre bazlı güven aralıkları ve açıklanabilirlik (#18).

Benchmark (#16) çıktıları üzerinde çalışır. Testler zaten bir kez açılmıştır; buradaki analizler
**test sonrası incelemedir** ve hiçbir model veya seçim değiştirilmez.

- **Güven aralıkları:** Hücre bazlı yeniden örneklemeyle (bootstrap, B = 2000) hesaplanır. Döngüler
  bağımsız sayılmaz, bir hücrenin tüm döngüleri birlikte seçilir. İki modelin farkı aynı hücre
  örnekleriyle (eşleştirilmiş) hesaplanır.
- **Grafikler:** Gerçek–tahmin, SOH ve yaş aralığına göre hata, en iyi ve en kötü hücrelerin eğrileri.
- **Alt gruplar:** Veri seti, protokol ve batch kırılımları. Az hücreli gruplar işaretlenir (n < 5).
- **Önem:** Kaydedilmiş ağaç modellerinde permütasyon önemi. Öznitelikler birbiriyle ilişkili olduğundan
  önem değeri nedensel etki olarak yorumlanmaz.

Bulgular ``findings.md`` dosyasında **gözlem** (ölçülen) ve **hipotez** (yorum) olarak ayrı yazılır.

Kullanım::

    python -m src.analysis.errors --benchmark reports/benchmark --features reports/real/features --out reports/errors
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.evaluation.metrics import per_cell_metrics

N_BOOT = 2000
SMALL_GROUP = 5
SOH_BINS = [0, 70, 75, 80, 85, 90, 95, 200]
AGE_BINS = [0, 50, 100, 200, 400, 800, 1600, 10000]


# --------------------------------------------------------------------------- bootstrap


def bootstrap_ci(cell_mae: np.ndarray, n_boot: int = N_BOOT, seed: int = 0, alpha: float = 0.05) -> tuple[float, float, float]:
    """Hücre MAE'lerinin ortalaması (makro MAE) için yüzdelik bootstrap aralığı."""
    x = np.asarray(cell_mae, float)
    x = x[~np.isnan(x)]
    if len(x) == 0:
        return np.nan, np.nan, np.nan
    rng = np.random.default_rng(seed)
    boots = x[rng.integers(0, len(x), (n_boot, len(x)))].mean(axis=1)
    return float(x.mean()), float(np.quantile(boots, alpha / 2)), float(np.quantile(boots, 1 - alpha / 2))


def paired_diff_ci(a: pd.Series, b: pd.Series, n_boot: int = N_BOOT, seed: int = 0, alpha: float = 0.05) -> dict:
    """Aynı hücrelerde makro MAE farkı (a − b) için eşleştirilmiş bootstrap; negatif = a daha iyi."""
    j = pd.concat([a.rename("a"), b.rename("b")], axis=1).dropna()
    if j.empty:
        return {"n_cells": 0, "diff": np.nan, "lo": np.nan, "hi": np.nan, "p_a_better": np.nan}
    d = (j["a"] - j["b"]).to_numpy()
    rng = np.random.default_rng(seed)
    boots = d[rng.integers(0, len(d), (n_boot, len(d)))].mean(axis=1)
    return {"n_cells": int(len(d)), "diff": float(d.mean()), "lo": float(np.quantile(boots, alpha / 2)),
            "hi": float(np.quantile(boots, 1 - alpha / 2)), "p_a_better": float((boots < 0).mean())}


# --------------------------------------------------------------------------- yükleme


def load_predictions(bench: Path) -> pd.DataFrame:
    files = sorted((bench / "predictions").glob("*.csv.gz"))
    if not files:
        raise FileNotFoundError(f"{bench}/predictions altında tahmin dosyası yok")
    return pd.concat([pd.read_csv(f) for f in files], ignore_index=True)


def cell_table(pred: pd.DataFrame) -> pd.DataFrame:
    """Senaryo × görev × model × öznitelik kümesi × katlama × hücre başına metrikler."""
    keys = ["scenario", "task", "model", "feature_set", "fold"]
    parts = []
    for k, g in pred.groupby(keys, sort=False):
        pc = per_cell_metrics(g)
        for name, v in zip(keys, k):
            pc[name] = v
        parts.append(pc)
    return pd.concat(parts, ignore_index=True)


# --------------------------------------------------------------------------- tablolar


def ci_table(cells: pd.DataFrame, n_boot: int = N_BOOT) -> pd.DataFrame:
    rows = []
    for (sc, task, model, fs), g in cells.groupby(["scenario", "task", "model", "feature_set"], sort=False):
        mean, lo, hi = bootstrap_ci(g["mae"].to_numpy(), n_boot)
        rows.append(dict(scenario=sc, task=task, model=model, feature_set=fs, n_cells=int(g["mae"].notna().sum()),
                         mae_macro=mean, ci_lo=lo, ci_hi=hi, coverage=float(g["coverage"].mean())))
    return pd.DataFrame(rows)


def comparison_table(cells: pd.DataFrame, reference: dict[str, tuple[str, str]], n_boot: int = N_BOOT) -> pd.DataFrame:
    """Her öğrenilen modelin, aynı hücrelerde görev başına referans modele göre farkı."""
    rows = []
    idx = ["scenario", "task", "dataset_id", "cell_id", "fold"]
    for (sc, task), g in cells.groupby(["scenario", "task"], sort=False):
        if task not in reference:
            continue
        rm, rf = reference[task]
        ref = g[(g.model == rm) & (g.feature_set == rf)].set_index(idx)["mae"]
        if ref.empty:
            continue
        for (model, fs), h in g.groupby(["model", "feature_set"]):
            if (model, fs) == (rm, rf) or model in ("train_mean", "soh_persistence_ref"):
                continue
            r = paired_diff_ci(h.set_index(idx)["mae"], ref, n_boot)
            rows.append(dict(scenario=sc, task=task, model=model, feature_set=fs, reference=f"{rm}/{rf}", **r))
    return pd.DataFrame(rows)


def binned_errors(pred: pd.DataFrame, features: pd.DataFrame | None) -> pd.DataFrame:
    """SOH (gerçek) ve yaş aralığına göre MAE; her kutuda hücre sayısı da verilir."""
    p = pred.copy()
    p["abs_err"] = (p["y_pred"] - p["y_true"]).abs()
    if "label_cycle" not in p:
        p["label_cycle"] = np.nan
    out = []
    for name, col, bins in (("yaş (döngü)", "label_cycle", AGE_BINS),):
        p["bin"] = pd.cut(p[col], bins, right=False)
        for (sc, task, model, fs, b), g in p.groupby(["scenario", "task", "model", "feature_set", "bin"], observed=True):
            out.append(dict(scenario=sc, task=task, model=model, feature_set=fs, by=name, bin=str(b),
                            n_cells=g.cell_id.nunique(), mae=g.abs_err.mean()))
    soh = p[p.task == "soh"].copy()
    soh["bin"] = pd.cut(soh["y_true"], SOH_BINS, right=False)
    for (sc, model, fs, b), g in soh.groupby(["scenario", "model", "feature_set", "bin"], observed=True):
        out.append(dict(scenario=sc, task="soh", model=model, feature_set=fs, by="gerçek SOH (%)", bin=str(b),
                        n_cells=g.cell_id.nunique(), mae=g.abs_err.mean()))
    t = pd.DataFrame(out)
    if len(t):
        t["small_group"] = t["n_cells"] < SMALL_GROUP
    return t


def subgroup_table(cells: pd.DataFrame, meta: pd.DataFrame) -> pd.DataFrame:
    m = cells.merge(meta[["dataset_id", "cell_id", "protocol", "batch_id"]], on=["dataset_id", "cell_id"], how="left")
    rows = []
    for by in ("dataset_id", "protocol", "batch_id"):
        for (sc, task, model, fs, v), g in m.groupby(["scenario", "task", "model", "feature_set", by], dropna=False):
            rows.append(dict(scenario=sc, task=task, model=model, feature_set=fs, by=by, group=str(v),
                             n_cells=int(g.cell_id.nunique()), mae_macro=float(g["mae"].mean()),
                             small_group=g.cell_id.nunique() < SMALL_GROUP))
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- permütasyon önemi


def permutation_importance_saved(bench: Path, features: pd.DataFrame, labels: pd.DataFrame, n_repeats: int = 5,
                                 seed: int = 0, max_models: int = 12) -> pd.DataFrame:
    """Kaydedilmiş ağaç modelleri için hedef test hücrelerinde (test sonrası) permütasyon önemi."""
    from sklearn.inspection import permutation_importance

    from src.models.registry import load_model
    from src.splits import add_cell_key

    model_files = sorted((bench / "models").glob("*__f0__*.joblib"))[:max_models]
    if not model_files:
        return pd.DataFrame()
    pred_files = {p.name.replace(".csv.gz", ""): p for p in (bench / "predictions").glob("*.csv.gz")}
    keys = ["dataset_id", "cell_id", "cycle_index"]
    lab = labels[keys + ["soh_pct", "rul_cycles"]]
    rows = []
    for mf in model_files:
        stem = mf.name.replace(".joblib", "")
        if stem not in pred_files:
            continue
        pkg = load_model(mf)
        test_keys = pd.read_csv(pred_files[stem], usecols=keys)
        df = test_keys.merge(features, on=keys).merge(lab, on=keys)
        task = pkg["meta"]["task"]
        y = df["soh_pct"] if task == "soh" else df["rul_cycles"]
        ok = y.notna()
        df, y = df[ok], y[ok]
        if len(df) > 5000:
            df = df.sample(5000, random_state=seed)
            y = y.loc[df.index]
        r = permutation_importance(pkg["model"], df[pkg["features"]], y, n_repeats=n_repeats, random_state=seed,
                                   scoring="neg_mean_absolute_error", n_jobs=1)
        for f, m_, s_ in zip(pkg["features"], r.importances_mean, r.importances_std):
            rows.append(dict(model_file=mf.name, scenario=pkg["meta"]["scenario"], task=task, model=pkg["meta"]["model"],
                             feature_set=pkg["meta"]["feature_set"], feature=f, mae_increase=m_, std=s_))
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- grafikler


def _plt():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.axisbelow": True,
                         "grid.color": "#e4e3dd", "grid.linewidth": 0.6, "font.size": 9, "legend.frameon": False})
    return plt


def plot_scenario(pred: pd.DataFrame, cells: pd.DataFrame, sc: str, task: str, model: str, fs: str, out: Path) -> list[Path]:
    plt = _plt()
    p = pred[(pred.scenario == sc) & (pred.task == task) & (pred.model == model) & (pred.feature_set == fs)]
    if p.empty:
        return []
    unit = "SOH (%)" if task == "soh" else "RUL (döngü)"
    files = []
    fig, ax = plt.subplots(figsize=(4.6, 4.2))
    ax.scatter(p.y_true, p.y_pred, s=6, alpha=0.35, color="#2a78d6", edgecolor="none")
    lim = [np.nanmin([p.y_true.min(), p.y_pred.min()]), np.nanmax([p.y_true.max(), p.y_pred.max()])]
    ax.plot(lim, lim, color="#3d3c36", lw=1, ls="--")
    ax.set(xlabel=f"gerçek {unit}", ylabel=f"tahmin {unit}", title=f"{sc}\n{task.upper()} · {model}/{fs}")
    ax.title.set_fontsize(8)
    f = out / f"scatter__{sc}__{task}__{model}__{fs}.png"
    fig.tight_layout(); fig.savefig(f, dpi=130); plt.close(fig); files.append(f)

    c = cells[(cells.scenario == sc) & (cells.task == task) & (cells.model == model) & (cells.feature_set == fs)].dropna(subset=["mae"])
    if len(c) >= 2:
        pick = pd.concat([c.nsmallest(2, "mae").assign(kind="en iyi"), c.nlargest(2, "mae").assign(kind="en kötü")])
        fig, axes = plt.subplots(1, len(pick), figsize=(3.2 * len(pick), 3), sharey=True)
        for ax, r in zip(np.atleast_1d(axes), pick.itertuples()):
            g = p[(p.cell_id == r.cell_id) & (p.dataset_id == r.dataset_id)].sort_values("label_cycle")
            ax.plot(g.label_cycle, g.y_true, color="#3d3c36", lw=1.6, label="gerçek")
            ax.plot(g.label_cycle, g.y_pred, color="#eb6834", lw=1.2, label="tahmin")
            ax.set_title(f"{r.kind}: {r.cell_id}\nMAE {r.mae:.2f}", fontsize=8)
            ax.set_xlabel("döngü")
        np.atleast_1d(axes)[0].set_ylabel(unit)
        np.atleast_1d(axes)[0].legend(fontsize=7)
        f = out / f"cells__{sc}__{task}__{model}__{fs}.png"
        fig.tight_layout(); fig.savefig(f, dpi=130); plt.close(fig); files.append(f)
    return files


def plot_ci(ci: pd.DataFrame, out: Path) -> list[Path]:
    plt = _plt()
    files = []
    for task in ci.task.unique():
        t = ci[(ci.task == task) & (ci.model != "soh_persistence_ref")].copy()
        if t.empty:
            continue
        t["label"] = t.scenario.str.replace("cross_domain_zero_shot__", "").str.replace("cross_domain_mit_source__", "MIT→ ") \
            .str.replace("in_domain__", "içi: ") + " · " + t.model + "/" + t.feature_set
        t = t.sort_values(["scenario", "mae_macro"])
        fig, ax = plt.subplots(figsize=(7, 0.22 * len(t) + 1.2))
        y = np.arange(len(t))
        ax.errorbar(t.mae_macro, y, xerr=[t.mae_macro - t.ci_lo, t.ci_hi - t.mae_macro], fmt="o", ms=4,
                    color="#2a78d6", ecolor="#8fb4e3", capsize=2)
        ax.set_yticks(y, t.label, fontsize=6)
        ax.invert_yaxis()
        ax.set_xlabel("makro MAE (" + ("pp" if task == "soh" else "döngü") + "), %95 hücre bootstrap aralığı")
        f = out / f"ci_{task}.png"
        fig.tight_layout(); fig.savefig(f, dpi=130); plt.close(fig); files.append(f)
    return files


# --------------------------------------------------------------------------- akış


REFERENCE = {"soh": ("ridge", "common"), "rul": ("slope_extrapolation", "history")}


def _md(df: pd.DataFrame, digits: int = 2) -> str:
    if df.empty:
        return "_(yok)_"
    f = lambda v: f"{v:.{digits}f}" if isinstance(v, (float, np.floating)) and not np.isnan(v) else ("" if isinstance(v, float) else str(v))  # noqa: E731
    lines = ["| " + " | ".join(df.columns) + " |", "|" + "|".join("---" for _ in df.columns) + "|"]
    lines += ["| " + " | ".join(f(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(lines)


def findings(ci: pd.DataFrame, comp: pd.DataFrame, sub: pd.DataFrame, imp: pd.DataFrame) -> str:
    """Ölçülen gözlemler ve onları açıklayan (sınanmamış) hipotezler ayrı listelenir."""
    obs, hyp = [], []
    for task in ("soh", "rul"):
        c = ci[(ci.task == task) & (ci.model != "soh_persistence_ref")]
        if c.empty:
            continue
        indom = c[c.scenario.str.startswith("in_domain")]
        cross = c[~c.scenario.str.startswith("in_domain")]
        for sc, g in c.groupby("scenario"):
            b = g.nsmallest(1, "mae_macro").iloc[0]
            obs.append(f"{task.upper()} · {sc}: en düşük makro MAE {b.model}/{b.feature_set} = {b.mae_macro:.2f} "
                       f"[%95 GA {b.ci_lo:.2f}–{b.ci_hi:.2f}], {b.n_cells} hücre.")
        if len(indom) and len(cross):
            obs.append(f"{task.upper()}: en iyi veri seti içi makro MAE ortalaması "
                       f"{indom.groupby('scenario').mae_macro.min().mean():.2f}, veri setleri arası "
                       f"{cross.groupby('scenario').mae_macro.min().mean():.2f}.")
    if len(comp):
        sig = comp[(comp.hi < 0)]
        worse = comp[(comp.lo > 0)]
        obs.append(f"Referansa göre eşleştirilmiş farkın %95 aralığı tümüyle sıfırın altında olan (daha iyi) "
                   f"{len(sig)}, üstünde olan (daha kötü) {len(worse)}, belirsiz {len(comp) - len(sig) - len(worse)} karşılaştırma var.")
    if len(sub):
        small = sub[sub.small_group]
        obs.append(f"Alt grup tablosundaki {len(small)} satır {SMALL_GROUP}'ten az hücreye dayanıyor; yorumlanmamalı.")
    if len(imp):
        top = imp.groupby(["task", "feature"]).mae_increase.mean().reset_index().sort_values("mae_increase", ascending=False)
        for task in top.task.unique():
            t = top[top.task == task].head(3)
            obs.append(f"{task.upper()} permütasyon önemi (test sonrası, ortalama): " +
                       ", ".join(f"{r.feature} (+{r.mae_increase:.2f})" for r in t.itertuples()))
    hyp += [
        "Veri setleri arası hata artışı; kimya, hücre biçimi, sıcaklık, şarj/deşarj rejimi ve ölçüm düzeninin "
        "birlikte değişmesinin toplam etkisidir. Tek bir etkene atfedilemez (docs/eda.md, karışıklık tablosu).",
        "Göreli şarj süresi öznitelikleri, rejimden bağımsız bir yaşlanma göstergesi olarak tasarlandı. "
        "Hedefte kötü sonuç verirlerse bu, şarj protokolünün (CC-CV ile hızlı şarj) yaşlanma imzasını değiştirdiğine işaret edebilir.",
        "RUL'da kapasite geçmişi (history) özniteliklerinin üstünlüğü, ömrün çoğunlukla mevcut bozulma hızından "
        "tahmin edilebildiğini gösterir. Bu üstünlük, diz (knee) noktası olan hücrelerde azalabilir.",
    ]
    return "\n".join(["# Hata analizi bulguları (#18)", "",
                      "> Bu dosya otomatik üretilir. **Gözlem** = ölçülen değer. **Hipotez** = gözlemi açıklayan, "
                      "henüz sınanmamış yorum.", "", "## Gözlemler", "", *[f"- {o}" for o in obs], "",
                      "## Hipotezler", "", *[f"- {h}" for h in hyp], ""])


def run(bench: str | Path, features_dir: str | Path, out: str | Path, n_boot: int = N_BOOT, importance: bool = True) -> dict:
    bench, fdir, out = Path(bench), Path(features_dir), Path(out)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    pred = load_predictions(bench)
    cells = cell_table(pred)
    cells.to_csv(out / "cell_metrics.csv", index=False)
    ci = ci_table(cells, n_boot)
    ci.to_csv(out / "bootstrap_ci.csv", index=False)
    comp = comparison_table(cells, REFERENCE, n_boot)
    comp.to_csv(out / "paired_vs_reference.csv", index=False)
    binned = binned_errors(pred, None)
    binned.to_csv(out / "binned_errors.csv", index=False)
    meta = pd.read_csv(fdir / "cells.csv") if (fdir / "cells.csv").is_file() else pd.DataFrame(columns=["dataset_id", "cell_id", "protocol", "batch_id"])
    sub = subgroup_table(cells, meta)
    sub.to_csv(out / "subgroups.csv", index=False)
    imp = pd.DataFrame()
    if importance and (bench / "models").is_dir():
        imp = permutation_importance_saved(bench, pd.read_csv(fdir / "features.csv.gz"), pd.read_csv(fdir / "cycle_labels.csv.gz"))
        imp.to_csv(out / "permutation_importance.csv", index=False)
    figs = plot_ci(ci, out / "figures")
    learned = ci[ci.model.isin(["random_forest", "xgboost"])]
    for (sc, task), g in learned.groupby(["scenario", "task"]):
        b = g.nsmallest(1, "mae_macro").iloc[0]
        figs += plot_scenario(pred, cells, sc, task, b.model, b.feature_set, out / "figures")
    (out / "findings.md").write_text(findings(ci, comp, sub, imp), encoding="utf-8")
    view = ci.assign(aralık=ci.apply(lambda r: f"{r.mae_macro:.2f} [{r.ci_lo:.2f}, {r.ci_hi:.2f}]", axis=1))
    lines = ["# Hücre bazlı güven aralıkları (#18)", "", f"Hücre bootstrap, B = {n_boot}; makro MAE [%95 GA].", ""]
    for task in ("soh", "rul"):
        v = view[view.task == task]
        if len(v):
            piv = v.pivot_table(index=["model", "feature_set"], columns="scenario", values="aralık", aggfunc="first").reset_index()
            lines += [f"## {task.upper()}", "", _md(piv), ""]
    if len(comp):
        lines += ["## Referansa göre eşleştirilmiş fark (model − referans; negatif = daha iyi)", "",
                  _md(comp[["scenario", "task", "model", "feature_set", "reference", "n_cells", "diff", "lo", "hi"]]), ""]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    info = {"n_predictions": len(pred), "n_cell_rows": len(cells), "figures": [f.name for f in figs], "n_boot": n_boot}
    (out / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    return info


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m src.analysis.errors")
    p.add_argument("--benchmark", default="reports/benchmark")
    p.add_argument("--features", default="reports/real/features")
    p.add_argument("--out", default="reports/errors")
    p.add_argument("--n-boot", type=int, default=N_BOOT)
    p.add_argument("--no-importance", action="store_true")
    a = p.parse_args(argv)
    info = run(a.benchmark, a.features, a.out, a.n_boot, not a.no_importance)
    print(f"{info['n_predictions']} tahmin satırı, {len(info['figures'])} grafik → {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
