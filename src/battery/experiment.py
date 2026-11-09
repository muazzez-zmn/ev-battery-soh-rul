from pathlib import Path
from datetime import datetime, timezone
import importlib.metadata
import json
import platform
import subprocess
import time
import numpy as np
import pandas as pd
from sklearn.model_selection import LeaveOneGroupOut
from .schema import FEATURES, cell_groups
from .targets import add_targets
from .models import make_model
from .metrics import score_predictions
from .nasa import sha256


def run(csv_path, output_dir, models=("mean", "rf", "xgb"), seeds=(42,), threshold=80.):
    started = time.perf_counter()
    out = Path(output_dir)
    if out.exists() and any(out.iterdir()):
        raise ValueError("Çıktı klasörü boş olmalı; eski deneyi üzerine yazmayın")
    out.mkdir(parents=True, exist_ok=True)
    df = add_targets(pd.read_csv(csv_path), threshold)
    df.to_csv(out / "targets.csv", index=False)
    predictions, scores, splits, timings, coverage = [], [], [], [], []
    for target in ("soh_pct", "rul_cycles"):
        usable = df.loc[df[target].notna() & df[FEATURES[1:]].notna().any(axis=1)].copy()
        for (dataset, cell), rows in df.groupby(["dataset_id", "cell_id"]):
            coverage.append({"dataset_id": dataset, "cell_id": cell, "target": target,
                             "total_rows": len(rows), "eligible_rows": int(rows.index.isin(usable.index).sum()),
                             "censored": bool(rows.censored.iloc[0])})
        groups = cell_groups(usable)
        if len(set(groups)) < 3:
            raise ValueError(f"{target}: en az üç gözlenmiş/uygun hücre gerekli")
        for fold, (train, test) in enumerate(LeaveOneGroupOut().split(usable, groups=groups)):
            train_df, test_df = usable.iloc[train], usable.iloc[test]
            train_groups, test_groups = sorted(set(groups[train])), sorted(set(groups[test]))
            assert not set(train_groups) & set(test_groups)
            splits.append({"target": target, "fold": fold, "train_cells": train_groups,
                           "test_cells": test_groups, "n_train": len(train), "n_test": len(test)})
            for seed in seeds:
                for name in models:
                    fit_start = time.perf_counter()
                    model = make_model(name, seed)
                    # Equal total weight per training cell.
                    counts = pd.Series(groups[train]).value_counts()
                    weights = np.array([1 / counts[g] for g in groups[train]])
                    weights *= len(weights) / weights.sum()
                    last_step = model.steps[-1][0]
                    model.fit(train_df[FEATURES], train_df[target], **{last_step+"__sample_weight": weights})
                    pred = model.predict(test_df[FEATURES])
                    result = test_df[["dataset_id", "cell_id", "cycle_index"]].copy()
                    result["truth"], result["prediction"] = test_df[target].to_numpy(), pred
                    result["target"], result["model"], result["seed"], result["fold"] = target, name, seed, fold
                    predictions.append(result)
                    timings.append({"target": target, "model": name, "seed": seed, "fold": fold,
                                    "seconds": time.perf_counter()-fit_start})
    all_preds = pd.concat(predictions, ignore_index=True)
    all_preds.to_csv(out / "predictions.csv", index=False)
    per_cell = []
    for (target, model, seed), part in all_preds.groupby(["target", "model", "seed"]):
        metrics, cell_table = score_predictions(part)
        scores.append({"target": target, "model": model, "seed": int(seed), **metrics})
        per_cell.append(cell_table.assign(target=target, model=model, seed=seed))
    score_table = pd.DataFrame(scores)
    score_table.to_csv(out / "metrics.csv", index=False)
    pd.concat(per_cell).to_csv(out / "per_cell_metrics.csv", index=False)
    pd.DataFrame(timings).to_csv(out / "timings.csv", index=False)
    pd.DataFrame(coverage).to_csv(out / "coverage.csv", index=False)
    (out / "splits.json").write_text(json.dumps(splits, indent=2), encoding="utf-8")
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL, text=True).strip()
    except (subprocess.SubprocessError, FileNotFoundError):
        commit = "uncommitted"
    metadata = {"kind": "development_pilot_not_external_validation", "created_at": datetime.now(timezone.utc).isoformat(),
                "data_sha256": sha256(csv_path), "git_commit": commit, "python": platform.python_version(),
                "platform": platform.platform(), "features": FEATURES, "models": list(models), "seeds": list(seeds),
                "threshold_pct": threshold, "q_ref": "nominal_capacity_Ah", "eol": "first_observed_crossing",
                "split": "leave_one_cell_out", "tuning": "none; fixed pilot parameters",
                "versions": {p: importlib.metadata.version(p) for p in ("numpy", "pandas", "scipy", "scikit-learn", "xgboost")},
                "elapsed_s": time.perf_counter()-started,
                "source_sha256": {p.name: sha256(p) for p in sorted(Path(__file__).parent.glob("*.py"))},
                "model_parameters": {name: make_model(name, seeds[0]).steps[-1][1].get_params() for name in models},
                "censoring": [{"dataset_id": dataset, "cell_id": cell, "censored": bool(part.censored.iloc[0])}
                              for (dataset, cell), part in df.groupby(["dataset_id", "cell_id"])]}
    (out / "config.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return score_table
