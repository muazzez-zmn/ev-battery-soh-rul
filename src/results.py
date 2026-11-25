"""Rapor tabloları: deney çıktılarından otomatik sonuç özeti (#21).

Rapordaki her tablo burada, kayıtlı çıktılardan üretilir. Elle sayı yazılmaz.

| Tablo | Kaynak |
|---|---|
| Veri özeti | ``reports/real/features/{cells,cell_labels}.csv`` |
| SOH ve RUL ana tablolar | ``reports/benchmark/summary.csv`` + ``reports/errors/bootstrap_ci.csv`` |
| Genelleme açığı | ``reports/benchmark/summary.csv`` |
| Model maliyeti | ``reports/benchmark/metrics.csv`` |
| Çalışmayan senaryolar | ``reports/benchmark/metrics.csv`` (``status`` ≠ ok) |

Çıktı: ``reports/results.md``. Her tablonun altında kaynağı ve üretim zamanı yazar.

Kullanım::

    python -m src.results --features reports/real/features --benchmark reports/benchmark --errors reports/errors --out reports/results.md
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

SCEN_ORDER = ("in_domain", "cross_domain_zero_shot", "cross_domain_mit_source")
NAMES = {"nasa": "NASA", "calce": "CALCE", "severson": "MIT"}


def _ds(s: str) -> str:
    return "+".join(NAMES.get(x, x) for x in str(s).split("+"))


def _f(v, d=2):
    return "—" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:.{d}f}"


def _md(df: pd.DataFrame) -> str:
    if df.empty:
        return "_(sonuç yok)_"
    lines = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "|".join("---" for _ in df.columns) + "|"]
    lines += ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(lines)


def data_table(fdir: Path) -> pd.DataFrame:
    cells = pd.read_csv(fdir / "cells.csv")
    cl = pd.read_csv(fdir / "cell_labels.csv")
    lab = pd.read_csv(fdir / "cycle_labels.csv.gz", usecols=["dataset_id", "cell_id", "label_cycle", "soh_pct", "rul_cycles"])
    first = lab[lab.label_cycle == 1].merge(cl[["dataset_id", "cell_id", "eol_threshold_pct"]], on=["dataset_id", "cell_id"])
    below0 = first[first.soh_pct < first.eol_threshold_pct]  # nominal referansla ilk geçerli döngüde zaten EOL altında
    with_rul = lab[lab.rul_cycles.notna()].drop_duplicates(["dataset_id", "cell_id"])
    rows = []
    for ds, g in cells.groupby("dataset_id"):
        c = cl[cl.dataset_id == ds]
        eol = c.loc[c.eol_observed, "eol_cycle"]
        rows.append({"Veri seti": NAMES.get(ds, ds), "Hücre": len(g), "Etiketli döngü": int((lab.dataset_id == ds).sum()),
                     "Kimya": ";".join(sorted(g.chemistry.dropna().unique())) or "belirtilmemiş",
                     "Nominal (Ah)": ";".join(f"{x:g}" for x in sorted(g.nominal_capacity_Ah.dropna().unique())),
                     "EOL gözlenen": int(c.eol_observed.sum()), "Sansürlü": int(c.censored.sum()),
                     "EOL medyan (döngü)": _f(float(eol.median()), 0) if len(eol) else "—",
                     "EOL aralığı": f"{int(eol.min())}–{int(eol.max())}" if len(eol) else "—",
                     "Başlangıçta EOL altı": int((below0.dataset_id == ds).sum()),
                     "RUL etiketli hücre": int((with_rul.dataset_id == ds).sum())})
    return pd.DataFrame(rows)


def main_table(summary: pd.DataFrame, ci: pd.DataFrame | None, task: str) -> pd.DataFrame:
    a = summary[(summary.task == task)].copy()
    if a.empty:
        return pd.DataFrame()
    if ci is not None and len(ci):
        a = a.merge(ci[["scenario", "task", "model", "feature_set", "ci_lo", "ci_hi"]], how="left",
                    on=["scenario", "task", "model", "feature_set"])
    else:
        a["ci_lo"] = a["ci_hi"] = np.nan
    a["fam_order"] = a.family.map({f: i for i, f in enumerate(SCEN_ORDER)}).fillna(9)
    a["Senaryo"] = np.where(a.family == "in_domain", "içi: " + a.target.map(_ds), a.sources.map(_ds) + " → " + a.target.map(_ds))
    best = a[a.model_kind != "reference"].groupby("Senaryo").mae_macro.min()

    def cell(r):
        s = _f(r.mae_macro)
        if r.folds > 1:
            s += f" ± {_f(r.mae_macro_std)}"
        if not np.isnan(r.ci_lo):
            s += f" [{_f(r.ci_lo)}, {_f(r.ci_hi)}]"
        if r.coverage < 0.999:
            s += f" (kapsama %{100 * r.coverage:.0f})"
        if r.model_kind != "reference" and np.isclose(r.mae_macro, best.get(r.Senaryo, np.nan)):
            s = f"**{s}**"
        return s

    a["değer"] = a.apply(cell, axis=1)
    a["Model"] = a.model + " / " + a.feature_set + np.where(a.model_kind == "reference", " (T1 dışı, ölçek)", "")
    order = a.sort_values(["fam_order", "Senaryo"]).Senaryo.drop_duplicates().tolist()
    piv = a.pivot_table(index="Model", columns="Senaryo", values="değer", aggfunc="first")[order]
    kind_order = {"baseline": 0, "learned": 1, "sequence": 2, "reference": 3}
    mk = a.drop_duplicates("Model").set_index("Model").model_kind.map(kind_order)
    piv = piv.loc[sorted(piv.index, key=lambda m: (mk.get(m, 9), m))]
    return piv.reset_index().fillna("—")


def gap_table(summary: pd.DataFrame) -> pd.DataFrame:
    a = summary[summary.model_kind.isin(["learned", "sequence", "baseline"])].copy()
    rows = []
    for (task, model, fs), g in a.groupby(["task", "model", "feature_set"]):
        indom = g[g.family == "in_domain"].mae_macro.mean()
        cross = g[g.family != "in_domain"].mae_macro.mean()
        rows.append({"Görev": task.upper(), "Model": f"{model} / {fs}", "Veri seti içi (ort.)": _f(indom),
                     "Veri setleri arası (ort.)": _f(cross),
                     "Oran (arası / içi)": _f(cross / indom) if indom and not np.isnan(indom) and not np.isnan(cross) else "—"})
    return pd.DataFrame(rows).sort_values(["Görev", "Model"])


def cost_table(metrics: pd.DataFrame) -> pd.DataFrame:
    ok = metrics[(metrics.status == "ok") & metrics.model_kind.isin(["learned", "sequence"])]
    if ok.empty:
        return pd.DataFrame()
    agg = ok.groupby(["model", "feature_set"]).agg(
        çalıştırma=("fit_seconds", "size"), süre_s_medyan=("fit_seconds", "median"),
        **({"parametre": ("n_params", "median")} if "n_params" in ok else {}),
        **({"en_iyi_epoch_medyan": ("best_epoch", "median")} if "best_epoch" in ok else {})).reset_index()
    for c in agg.columns:
        if agg[c].dtype.kind == "f":
            agg[c] = agg[c].map(lambda v: _f(v, 1))
    return agg


def build(fdir: str | Path, bench: str | Path, errors: str | Path | None, out: str | Path) -> str:
    fdir, bench = Path(fdir), Path(bench)
    summary = pd.read_csv(bench / "summary.csv")
    metrics = pd.read_csv(bench / "metrics.csv")
    ci = pd.read_csv(Path(errors) / "bootstrap_ci.csv") if errors and (Path(errors) / "bootstrap_ci.csv").is_file() else None
    info = json.loads((bench / "run_info.json").read_text(encoding="utf-8")) if (bench / "run_info.json").is_file() else {}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    src = f"_Kaynak: `{bench}`, `{fdir}`" + (f", `{errors}`" if errors else "") + f"; commit `{(info.get('commit') or 'yerel')[:7]}`; üretim {now}._"
    lines = ["# Sonuçlar", "", "> Bu dosya `python -m src.results` ile deney çıktılarından otomatik üretilir; elle düzenlenmez.", ""]
    lines += ["## 1. Veri", "", _md(data_table(fdir)), "",
              "EOL, nominal kapasitenin %80'idir. \"Başlangıçta EOL altı\" hücreler ilk geçerli döngüde bu eşiğin altındadır "
              "(ör. NASA'nın 4 °C hücreleri). Bu hücrelerde RUL tanımsızdır; SOH görevinde kullanılırlar.", "", src, ""]
    for i, task in enumerate(("soh", "rul"), start=2):
        unit = "yüzde puan" if task == "soh" else "döngü"
        lines += [f"## {i}. {task.upper()}: makro MAE ({unit})", "",
                  "Hücre başına MAE'nin hücreler arası ortalaması. Veri seti içi: 5 katlama ortalaması ± std. "
                  "Köşeli parantez: hücre bootstrap %95 güven aralığı. **Kalın**: senaryodaki en düşük (referans hariç).", "",
                  _md(main_table(summary, ci, task)), "", src, ""]
    lines += ["## 4. Genelleme açığı", "", "Aynı modelin veri seti içi ve veri setleri arası makro MAE ortalamaları.", "",
              _md(gap_table(summary)), "", src, ""]
    lines += ["## 5. Model maliyeti", "", _md(cost_table(metrics)), "", src, ""]
    sk = metrics[metrics.status != "ok"]
    if len(sk):
        sk = sk.groupby(["status"]).agg(adet=("scenario", "size"),
                                         örnek=("scenario", lambda s: ", ".join(sorted(set(s))[:3]))).reset_index()
        lines += ["## 6. Çalışmayan senaryolar ve gerekçeleri", "", _md(sk), "", src, ""]
    if info.get("versions"):
        lines += ["## Ortam", "", ", ".join(f"{k} {v}" for k, v in info["versions"].items() if v) +
                  f"; Python {info.get('python', '?')}; tohum {info.get('seed')}.", ""]
    text = "\n".join(lines)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(text, encoding="utf-8")
    return text


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m src.results")
    p.add_argument("--features", default="reports/real/features")
    p.add_argument("--benchmark", default="reports/benchmark")
    p.add_argument("--errors", default="reports/errors")
    p.add_argument("--out", default="reports/results.md")
    a = p.parse_args(argv)
    build(a.features, a.benchmark, a.errors, a.out)
    print(f"→ {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
