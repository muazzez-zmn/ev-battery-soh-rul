"""Veri setleri arası genelleme benchmark'ı (#16) ve veri seti içi karşılaştırma.

Her (senaryo, katlama, görev, model, öznitelik kümesi) için:

1. **Seçim:** Izgaradaki her yapılandırma kaynak *eğitim* hücreleriyle eğitilir ve kaynak *doğrulama*
   hücrelerinde makro MAE ile karşılaştırılır.
2. **Dondurma:** Seçim ``DataAccessGuard.freeze`` ile dondurulur. Seçimin özeti kaydedilir ve test
   bundan önce açılamaz.
3. **Son model:** Seçilen yapılandırma eğitim + doğrulama hücreleriyle yeniden eğitilir.
4. **Test:** Test hücreleri **bir kez** açılır, hücre bazlı tahminler yazılır.

Hedef veri setinde hiçbir şey (ölçekleyici, imputer, model) fit edilmez.

- **Split kaynağı:** ``splits/v1`` içindeki dosyalar. Hücreleri bilinmeyen senaryolar (Severson)
  ``configs/scenarios.yaml`` ve aynı tohumla çalışma anında üretilir; bu kayda geçirilir.
- **Etiket filtreleri:** RUL yalnız EOL'ü gözlenen hücrelerin EOL öncesi döngülerinde değerlendirilir.
  Sansürlü hücreler RUL metriğine girmez; sayıları raporlanır.

Kullanım::

    python -m src.benchmark run --features reports/real/features --out reports/benchmark
    python -m src.benchmark run --features /tmp/feat --out /tmp/bench --quick   # küçük ızgara
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.evaluation.metrics import per_cell_metrics, summarize
from src.features.build import FEATURE_SETS, KEYS, feature_columns
from src.models.registry import SPECS, build_model, cell_weights, fit_model, save_model
from src.splits import (SPLITS_DIR, DataAccessGuard, SplitManifest, build_manifests, load_groups, load_manifest,
                        load_scenarios)
from src.targets import check_feature_leakage

# görev → (model, öznitelik kümesi) listesi
EXPERIMENTS: dict[str, list[tuple[str, str]]] = {
    "soh": [("train_mean", "common"), ("ridge", "common"), ("random_forest", "common"), ("xgboost", "common"),
            ("random_forest", "extended"), ("xgboost", "extended"), ("lstm", "common"), ("transformer", "common"),
            ("soh_persistence_ref", "history")],
    "rul": [("train_mean", "common"), ("mean_life_minus_age", "common"), ("slope_extrapolation", "history"),
            ("ridge", "history"), ("random_forest", "common"), ("xgboost", "common"),
            ("random_forest", "history"), ("xgboost", "history"), ("lstm", "history"), ("transformer", "history")],
}
DEFAULT_FAMILIES = ("in_domain", "cross_domain_zero_shot", "cross_domain_mit_source")
MAX_TRAIN_ROWS_PER_CELL = 200  # eğitimde uzun hücreler eşit aralıkla seyreltilir; değerlendirme tüm satırlarda


def thin_per_cell(df: pd.DataFrame, max_rows: int = MAX_TRAIN_ROWS_PER_CELL) -> pd.DataFrame:
    """Her hücreden en çok ``max_rows`` satır, ömür boyunca eşit aralıklı (deterministik). Yalnız eğitim için."""
    if max_rows is None or df.empty:
        return df
    keep = []
    for _, g in df.groupby(["dataset_id", "cell_id"], sort=False):
        idx = g.index.to_numpy()
        keep.append(idx if len(idx) <= max_rows else idx[np.unique(np.linspace(0, len(idx) - 1, max_rows).round().astype(int))])
    return df.loc[np.concatenate(keep)]


@dataclass
class Store:
    features: pd.DataFrame
    cycle_labels: pd.DataFrame
    cell_labels: pd.DataFrame
    cells: pd.DataFrame

    @classmethod
    def load(cls, d: str | Path) -> "Store":
        d = Path(d)
        return cls(pd.read_csv(d / "features.csv.gz"), pd.read_csv(d / "cycle_labels.csv.gz"),
                   pd.read_csv(d / "cell_labels.csv"), pd.read_csv(d / "cells.csv"))


def task_frame(store: Store, task: str) -> pd.DataFrame:
    lab = store.cycle_labels[KEYS + ["soh_pct", "rul_cycles"]]
    df = store.features.merge(lab, on=KEYS, how="inner")
    if task == "soh":
        df = df[df["soh_pct"].notna()].assign(y=lambda d: d["soh_pct"])
    elif task == "rul":
        df = df[df["rul_cycles"].notna() & (df["rul_cycles"] >= 0)].assign(y=lambda d: d["rul_cycles"])
    else:
        raise ValueError(task)
    return df.drop(columns=["soh_pct", "rul_cycles"]).reset_index(drop=True)


def scenario_manifests(store: Store, families: tuple[str, ...], splits_dir: Path = SPLITS_DIR) -> tuple[list[SplitManifest], dict[str, str]]:
    """Kayıtlı split dosyalarını kullanır; eksik olanları (ör. Severson) aynı kurallarla çalışma anında üretir."""
    cells = store.cells.groupby("dataset_id")["cell_id"].apply(lambda s: sorted(s)).to_dict()
    built, _ = build_manifests(cells, load_scenarios(), load_groups())
    out, source = [], {}
    for m in built:
        if m.family not in families:
            continue
        path = Path(splits_dir) / f"{m.name}.json"
        if path.is_file():
            out.append(load_manifest(m.name, splits_dir))
            source[m.name] = f"splits/v1/{m.name}.json"
        else:
            out.append(m)
            source[m.name] = "çalışma anında üretildi (configs/scenarios.yaml, aynı tohum)"
    return out, source


def _fit(name: str, params: dict, seed: int, tr: pd.DataFrame, X_cols: list[str], use_weights: bool):
    m = build_model(name, params, seed)
    if getattr(m, "needs_context", False):  # sıralı model: tam hücre geçmişi gerekir, seyreltmeyi kendi yapar
        m.feature_cols = X_cols
        m.fit(tr[KEYS + ["label_cycle"] + X_cols], tr["y"].to_numpy(float))
        return m
    tr = thin_per_cell(tr)
    fit_model(m, tr[X_cols], tr["y"].to_numpy(float), cell_weights(tr) if use_weights else None)
    return m


def _predict(m, df: pd.DataFrame, X_cols: list[str]) -> np.ndarray:
    if not len(df):
        return np.array([])
    if getattr(m, "needs_context", False):
        return m.predict(df[KEYS + ["label_cycle"] + X_cols])
    return m.predict(df[X_cols])


def _fit_predict(name: str, params: dict, seed: int, tr: pd.DataFrame, X_cols: list[str], other: pd.DataFrame,
                 use_weights: bool) -> np.ndarray:
    return _predict(_fit(name, params, seed, tr, X_cols, use_weights), other, X_cols)


def run_one(df: pd.DataFrame, manifest: SplitManifest, fold: int, task: str, model: str, fset: str, seed: int,
            quick: bool = False, model_dir: Path | None = None,
            fixed_params: dict | None = None) -> tuple[pd.DataFrame, dict[str, Any]]:
    spec = SPECS[model]
    X_cols = FEATURE_SETS[fset] if spec.kind == "reference" else feature_columns(fset, task)
    if spec.kind != "reference":
        check_feature_leakage(X_cols, task)
    guard = DataAccessGuard(manifest, fold)
    tr, va = guard.train(df), guard.validation(df)
    rec: dict[str, Any] = dict(scenario=manifest.name, family=manifest.family, sources="+".join(manifest.sources),
                               target=manifest.target, fold=fold, task=task, model=model, feature_set=fset,
                               model_kind=spec.kind, seed=seed, n_train_cells=int(tr.cell_key.nunique()),
                               n_val_cells=int(va.cell_key.nunique()))
    if tr.empty:
        rec["status"] = "atlandı: eğitim satırı yok"
        return pd.DataFrame(), rec
    grid = [fixed_params] if fixed_params is not None else (spec.grid[:2] if quick else spec.grid)
    rec["selection_reused"] = fixed_params is not None  # ek tohumlar ilk tohumun seçimini kullanır
    t0 = time.time()
    scores = []
    for params in grid:
        if len(grid) == 1 or va.empty:
            scores.append(np.nan)
            continue
        p = _fit_predict(model, params, seed, tr, X_cols, va, spec.cell_weights)
        scores.append(summarize(va.assign(y_true=va["y"], y_pred=p))["mae_macro"])
    best = int(np.nanargmin(scores)) if np.isfinite(scores).any() else 0
    params = grid[best]
    rec["selection_hash"] = guard.freeze({"task": task, "model": model, "feature_set": fset, "params": params})
    rec.update(search_budget=len(grid), val_mae_macro=scores[best], selected_params=json.dumps(params, sort_keys=True))
    m = _fit(model, params, seed, guard.train_final(df), X_cols, spec.cell_weights)
    rec["fit_seconds"] = round(time.time() - t0, 2)
    if hasattr(m, "info"):
        info = m.info()
        rec.update({k: info[k] for k in ("n_params", "best_epoch", "epochs_run", "device", "short_history_frac")})
        rec["train_curve"] = json.dumps(info["curve"])
    te = guard.test(df)
    rec["n_test_cells"] = int(te.cell_key.nunique())
    pred = te[KEYS + ["label_cycle"]].assign(y_true=te["y"].to_numpy(float), y_pred=_predict(m, te, X_cols))
    rec.update(summarize(pred))
    rec["access_log"] = ",".join(guard.log)
    rec["status"] = "ok"
    if model_dir is not None and spec.kind == "learned":  # sıralı modeller torch durumuyla ayrı kaydedilir (#19)
        path = model_dir / f"{manifest.name}__f{fold}__{task}__{model}__{fset}.joblib"
        save_model(path, m, X_cols, {k: rec[k] for k in ("scenario", "fold", "task", "model", "feature_set",
                                                          "selected_params", "selection_hash", "seed")})
        rec["model_path"] = str(path)
    return pred, rec


def run_benchmark(store: Store, out: str | Path, families: tuple[str, ...] = DEFAULT_FAMILIES, seed: int = 2024,
                  quick: bool = False, tasks: tuple[str, ...] = ("soh", "rul"), models: set[str] | None = None,
                  save_models: bool = False, sequence_families: tuple[str, ...] | None = None) -> pd.DataFrame:
    out = Path(out)
    (out / "predictions").mkdir(parents=True, exist_ok=True)
    manifests, split_source = scenario_manifests(store, families)
    rows = []
    for task in tasks:
        df = task_frame(store, task)
        for m in manifests:
            for fold in [f.fold for f in m.folds]:
                for model, fset in EXPERIMENTS[task]:
                    if models and model not in models:
                        continue
                    if SPECS[model].kind == "sequence" and sequence_families and m.family not in sequence_families:
                        rows.append(dict(scenario=m.name, family=m.family, fold=fold, task=task, model=model, feature_set=fset,
                                         status="atlandı: hesaplama bütçesi (--sequence-families)",
                                         split_source=split_source[m.name]))
                        continue
                    # sıralı modeller: çapraz senaryolarda 3 tohum; veri seti içinde 5 katlama zaten varyans verir
                    n_seeds = SPECS[model].n_seeds if m.family != "in_domain" else 1
                    chosen = None
                    for s_i in range(n_seeds):
                        sd = seed + s_i
                        try:
                            pred, rec = run_one(df, m, fold, task, model, fset, sd, quick,
                                                out / "models" if save_models and s_i == 0 else None, chosen)
                            if s_i == 0 and rec.get("status") == "ok":
                                chosen = json.loads(rec["selected_params"])
                        except ImportError as e:  # ör. xgboost veya torch kurulu değil
                            pred, rec = pd.DataFrame(), dict(scenario=m.name, family=m.family, fold=fold, task=task,
                                                             model=model, feature_set=fset, seed=sd, status=f"atlandı: {e}")
                        rec["split_source"] = split_source[m.name]
                        rows.append(rec)
                        if len(pred):
                            suffix = f"__s{sd}" if n_seeds > 1 else ""
                            pred.assign(scenario=m.name, fold=fold, task=task, model=model, feature_set=fset, seed=sd).to_csv(
                                out / "predictions" / f"{m.name}__f{fold}__{task}__{model}__{fset}{suffix}.csv.gz", index=False)
                        print(f"[{task}] {m.name} f{fold} {model}/{fset} s{sd}: {rec.get('status')} "
                              f"MAE={rec.get('mae_macro', float('nan')):.3g}", flush=True)
                        if str(rec.get("status", "")).startswith("atlandı"):
                            break
    metrics = pd.DataFrame(rows)
    metrics.to_csv(out / "metrics.csv", index=False)
    (out / "run_info.json").write_text(json.dumps(run_info(seed, quick, families, split_source), ensure_ascii=False,
                                                  indent=2), encoding="utf-8")
    write_summary(metrics, store, out)
    return metrics


def run_info(seed: int, quick: bool, families, split_source: dict[str, str]) -> dict[str, Any]:
    import importlib
    import os
    import platform

    versions = {}
    for mod in ("numpy", "pandas", "sklearn", "xgboost", "torch"):
        try:
            versions[mod] = importlib.import_module(mod).__version__
        except ImportError:
            versions[mod] = None
    return {"seed": seed, "quick": quick, "families": list(families), "split_source": split_source,
            "versions": versions, "python": platform.python_version(), "commit": os.environ.get("GITHUB_SHA"),
            "grids": {k: v.grid for k, v in SPECS.items()}, "experiments": EXPERIMENTS}


# --------------------------------------------------------------------------- özet, matrisler, grafikler


def _fmt(v, digits=2):
    return "" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:.{digits}f}"


def aggregate(metrics: pd.DataFrame) -> pd.DataFrame:
    ok = metrics[metrics.status == "ok"]
    g = ok.groupby(["task", "family", "scenario", "sources", "target", "model", "feature_set", "model_kind"])
    agg = g.agg(folds=("fold", "nunique"), seeds=("seed", "nunique"), n_test_cells=("n_test_cells", "sum"),
                coverage=("coverage", "mean"),
                mae_macro=("mae_macro", "mean"), mae_macro_std=("mae_macro", "std"), rmse_macro=("rmse_macro", "mean"),
                bias_macro=("bias_macro", "mean"), mae_micro=("mae_micro", "mean")).reset_index()
    return agg


def transfer_matrix(agg: pd.DataFrame, task: str, model: str, fset: str) -> pd.DataFrame:
    a = agg[(agg.task == task) & (agg.model == model) & (agg.feature_set == fset)]
    return a.pivot_table(index="sources", columns="target", values="mae_macro", aggfunc="first")


def _md(df: pd.DataFrame) -> str:
    if df.empty:
        return "_(sonuç yok)_"
    cols = list(df.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df.itertuples(index=False):
        lines.append("| " + " | ".join(_fmt(v) if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(lines)


def write_summary(metrics: pd.DataFrame, store: Store, out: Path) -> None:
    agg = aggregate(metrics)
    agg.to_csv(out / "summary.csv", index=False)
    lines = ["# Benchmark özeti (#16)", "",
             "Makro MAE: önce hücre başına, sonra hücreler arası ortalama. SOH yüzde puan, RUL döngü. "
             "Veri seti içi satırlar 5 katlamanın ortalamasıdır; LSTM/Transformer veri setleri arası satırları 3 tohumun "
             "ortalamasıdır (± std). `soh_persistence_ref` T1 dışıdır "
             "(bir önceki döngünün ölçülen kapasitesini kullanır), yalnız ölçek için verilir.", ""]
    cl = store.cell_labels
    cens = cl.groupby("dataset_id").agg(cells=("cell_id", "size"), eol_observed=("eol_observed", "sum"),
                                        censored=("censored", "sum")).reset_index()
    lines += ["## Hücreler ve sansür", "", _md(cens), ""]
    for task in ("soh", "rul"):
        a = agg[agg.task == task].copy()
        if a.empty:
            continue
        a["senaryo"] = a["sources"] + " → " + a["target"]
        a["model"] = a["model"] + " / " + a["feature_set"]
        a["değer"] = a.apply(lambda r: _fmt(r.mae_macro) + (f" ± {_fmt(r.mae_macro_std)}" if r.folds > 1 or r.seeds > 1 else "")
                             + ("" if r.coverage >= 0.999 else f" (kapsama {r.coverage:.0%})"), axis=1)
        piv = a.pivot_table(index="model", columns="senaryo", values="değer", aggfunc="first").reset_index()
        unit = "yüzde puan" if task == "soh" else "döngü"
        lines += [f"## {task.upper()}: makro MAE ({unit})", "", _md(piv), ""]
        learned = a[a.model_kind.isin(["learned", "sequence"])]
        if len(learned):
            gap = learned.assign(kind=np.where(learned.family == "in_domain", "içi", "arası"))
            g = gap.groupby(["model", "kind"])["mae_macro"].mean().unstack()
            if {"içi", "arası"} <= set(g.columns):
                g["oran (arası/içi)"] = g["arası"] / g["içi"]
            lines += [f"### {task.upper()}: veri seti içi ve arası (öğrenilen modeller, senaryo ortalaması)", "",
                      _md(g.reset_index()), ""]
    skipped = metrics[metrics.status != "ok"]
    if len(skipped):
        lines += ["## Çalışmayan senaryolar", "", _md(skipped[["scenario", "fold", "task", "model", "feature_set", "status"]]), ""]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for task, model, fset in [("soh", "xgboost", "common"), ("soh", "random_forest", "common"), ("rul", "xgboost", "history"),
                              ("rul", "random_forest", "history")]:
        tm = transfer_matrix(agg, task, model, fset)
        if not tm.empty:
            tm.to_csv(out / f"transfer_matrix__{task}__{model}__{fset}.csv")
    try:
        plot_gap(agg, out)
    except Exception as e:  # grafik başarısızlığı sonuçları engellemez
        print(f"grafik üretilemedi: {e}")


def plot_gap(agg: pd.DataFrame, out: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = {"in_domain": "#2a78d6", "cross_domain_zero_shot": "#eb6834", "cross_domain_mit_source": "#1baf7a"}
    for task in ("soh", "rul"):
        a = agg[(agg.task == task) & (agg.model_kind != "reference")].copy()
        if a.empty:
            continue
        a["label"] = a["model"] + "/" + a["feature_set"]
        scen = list(dict.fromkeys(a.sort_values("family")["sources"] + "→" + a.sort_values("family")["target"]))
        models = list(dict.fromkeys(a["label"]))
        fig, ax = plt.subplots(figsize=(max(7, 0.9 * len(models) * len(scen) / 3 + 3), 4))
        width = 0.8 / max(1, len(scen))
        for j, sc in enumerate(scen):
            sub = a[(a.sources + "→" + a.target) == sc].set_index("label").reindex(models)
            fam = sub["family"].dropna().iloc[0] if sub["family"].notna().any() else "in_domain"
            ax.bar(np.arange(len(models)) + j * width, sub["mae_macro"], width * 0.92, label=sc,
                   color=colors.get(fam, "#6b6a63"), alpha=0.55 + 0.45 * (j % 2), edgecolor="white")
        ax.set_xticks(np.arange(len(models)) + 0.4 - width / 2, models, rotation=35, ha="right", fontsize=7)
        ax.set_ylabel("makro MAE (" + ("pp" if task == "soh" else "döngü") + ")")
        ax.set_title(f"{task.upper()}: veri seti içi (mavi) ve arası (turuncu/yeşil)")
        ax.legend(fontsize=7, ncol=2, frameon=False)
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout()
        fig.savefig(out / f"gap_{task}.png", dpi=130)
        plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m src.benchmark")
    p.add_argument("command", choices=["run"])
    p.add_argument("--features", required=True)
    p.add_argument("--out", default="reports/benchmark")
    p.add_argument("--families", nargs="+", default=list(DEFAULT_FAMILIES))
    p.add_argument("--tasks", nargs="+", default=["soh", "rul"])
    p.add_argument("--models", nargs="*", default=None)
    p.add_argument("--seed", type=int, default=2024)
    p.add_argument("--quick", action="store_true", help="her modelde en çok 2 yapılandırma (hızlı deneme)")
    p.add_argument("--save-models", action="store_true")
    p.add_argument("--sequence-families", nargs="*", default=None,
                   help="LSTM/Transformer yalnız bu ailelerde çalışır (hesaplama bütçesi; diğerleri 'atlandı' olarak kaydedilir)")
    a = p.parse_args(argv)
    m = run_benchmark(Store.load(a.features), a.out, tuple(a.families), a.seed, a.quick, tuple(a.tasks),
                      set(a.models) if a.models else None, a.save_models,
                      tuple(a.sequence_families) if a.sequence_families else None)
    print(f"{int((m.status == 'ok').sum())}/{len(m)} çalıştırma tamam → {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
