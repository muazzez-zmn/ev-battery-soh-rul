"""Az hedef verisiyle uyarlama (#17, P2).

Her veri setleri arası senaryo (kaynak → hedef) ve her etiket bütçesi ``k`` (hedeften etiketli hücre sayısı)
için hedef hücreler **uyarlama** (k hücre) ve **test** (kalanlar) olarak ayrılır. Aynı fiziksel hücre iki
grupta bulunmaz. Ayrım tohumla ``R`` kez tekrarlanır.

Üç yöntem aynı test hücrelerinde karşılaştırılır:

| Yöntem | Eğitim verisi |
|---|---|
| ``zero_shot`` | yalnız kaynak hücreler |
| ``source_plus_target`` | kaynak + k hedef hücre (hedef hücreler ağırlık olarak kaynağın tamamına eşit) |
| ``target_only`` | yalnız k hedef hücre |

- **Hiperparametreler:** Kaynakta sabitlenir (ızgaranın ilk yapılandırması). Hedef etiketleri seçimde kullanılmaz.
- **Etiket bütçesi:** k hücre ve bu hücrelerin tüm döngüleri. Kayıtta hücre ve etiketli döngü sayısı yazılır.
- **Transfer kazancı:** zero_shot MAE − source_plus_target MAE. Pozitif değer kazanç, negatif değer negatif
  transferdir ve aynı tabloda gösterilir.

Kullanım::

    python -m src.adaptation --features reports/real/features --out reports/adaptation
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from src.benchmark import Store, task_frame, thin_per_cell
from src.evaluation.metrics import summarize
from src.features.build import feature_columns
from src.models.registry import SPECS, build_model, fit_model
from src.splits import load_scenarios

BUDGETS = (1, 2, 4)
REPEATS = 5
CHOICES = {"soh": [("random_forest", "common"), ("ridge", "common")],
           "rul": [("random_forest", "history"), ("ridge", "history")]}


def _weights(df: pd.DataFrame, target: str) -> np.ndarray:
    """Her hücre eşit; hedef hücrelerin toplam ağırlığı kaynak hücrelerin toplamına eşit."""
    n = df.groupby(["dataset_id", "cell_id"])["cell_id"].transform("size").to_numpy(float)
    w = 1.0 / n
    is_t = (df["dataset_id"] == target).to_numpy()
    if is_t.any() and (~is_t).any():
        w[is_t] *= w[~is_t].sum() / w[is_t].sum()
    return w * len(w) / w.sum()


def _fit_predict(model: str, cols: list[str], train: pd.DataFrame, test: pd.DataFrame, target: str, seed: int) -> np.ndarray:
    m = build_model(model, SPECS[model].grid[0], seed)
    t = thin_per_cell(train)
    fit_model(m, t[cols], t["y"].to_numpy(float), _weights(t, target))
    return m.predict(test[cols])


def run(store: Store, out: str | Path, budgets=BUDGETS, repeats: int = REPEATS, seed: int = 2024) -> pd.DataFrame:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    have = set(store.cells.dataset_id)
    scen = [s for s in load_scenarios()["cross_domain"] if set(s["sources"]) | {s["target"]} <= have]
    rows = []
    for task in ("soh", "rul"):
        df = task_frame(store, task)
        for sc in scen:
            src = df[df.dataset_id.isin(sc["sources"])]
            tgt = df[df.dataset_id == sc["target"]]
            cells = sorted(tgt.cell_id.unique())
            name = f"{'+'.join(sorted(sc['sources']))}→{sc['target']}"
            for k in budgets:
                if len(cells) < k + 2:
                    rows.append(dict(task=task, scenario=name, budget_cells=k, status="atlandı: hedefte yeterli hücre yok"))
                    continue
                for r in range(repeats):
                    rng = np.random.default_rng(seed + 1000 * k + r)
                    adapt = set(rng.choice(cells, k, replace=False))
                    a, te = tgt[tgt.cell_id.isin(adapt)], tgt[~tgt.cell_id.isin(adapt)]
                    for model, fset in CHOICES[task]:
                        cols = feature_columns(fset, task)
                        res = {}
                        for method, train in (("zero_shot", src), ("source_plus_target", pd.concat([src, a])),
                                              ("target_only", a)):
                            p = _fit_predict(model, cols, train, te, sc["target"], seed)
                            res[method] = summarize(te[["dataset_id", "cell_id"]].assign(y_true=te["y"].to_numpy(), y_pred=p))["mae_macro"]
                        rows.append(dict(task=task, scenario=name, model=model, feature_set=fset, budget_cells=k, repeat=r,
                                         adapt_cells=";".join(sorted(adapt)), labelled_cycles=int(len(a)),
                                         n_test_cells=int(te.cell_id.nunique()), status="ok",
                                         **{f"mae_{m}": v for m, v in res.items()},
                                         transfer_gain=res["zero_shot"] - res["source_plus_target"],
                                         vs_target_only=res["target_only"] - res["source_plus_target"]))
                print(f"[{task}] {name} k={k} tamam", flush=True)
    t = pd.DataFrame(rows)
    t.to_csv(out / "adaptation_runs.csv", index=False)
    ok = t[t.status == "ok"]
    if len(ok):
        agg = ok.groupby(["task", "scenario", "model", "feature_set", "budget_cells"]).agg(
            tekrar=("repeat", "nunique"), mae_zero_shot=("mae_zero_shot", "mean"),
            mae_source_plus_target=("mae_source_plus_target", "mean"), mae_target_only=("mae_target_only", "mean"),
            transfer_gain=("transfer_gain", "mean"), negative_transfer_frac=("transfer_gain", lambda g: float((g < 0).mean())),
            labelled_cycles=("labelled_cycles", "mean")).reset_index()
        agg.to_csv(out / "adaptation_summary.csv", index=False)
        lines = ["# Az hedef verisiyle uyarlama (#17)", "",
                 f"Makro MAE (SOH pp, RUL döngü); {repeats} rastgele uyarlama hücresi seçiminin ortalaması. "
                 "Transfer kazancı = zero_shot − kaynak+hedef (negatif = negatif transfer). "
                 "Hiperparametreler kaynakta sabit; hedef etiketleri seçimde kullanılmadı.", ""]
        cols = list(agg.columns)
        lines += ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
        for r in agg.itertuples(index=False):
            lines.append("| " + " | ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in r) + " |")
        (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return t


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m src.adaptation")
    p.add_argument("--features", default="reports/real/features")
    p.add_argument("--out", default="reports/adaptation")
    p.add_argument("--repeats", type=int, default=REPEATS)
    a = p.parse_args(argv)
    t = run(Store.load(a.features), a.out, repeats=a.repeats)
    print(f"{int((t.status == 'ok').sum())} uyarlama çalıştırması → {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
