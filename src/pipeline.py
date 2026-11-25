"""Uçtan uca deney akışı: veri → split → model → değerlendirme → kayıt."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.data.split import apply_split, cell_holdout_split
from src.data.synthetic import make_synthetic_cells
from src.evaluation.metrics import regression_metrics
from src.models.registry import build_model
from src.utils.reproducibility import hash_dataframe, set_global_seed, split_id
from src.utils.tracking import ExperimentRun


def load_data(data_cfg: dict[str, Any], seed: int) -> pd.DataFrame:
    source = data_cfg["source"]
    if source == "synthetic":
        return make_synthetic_cells(seed=seed, **data_cfg.get("synthetic", {}))
    raise NotImplementedError(
        f"Veri kaynağı {source!r} henüz yok; adaptörler #5–#7 kapsamında eklenecek."
    )


def run_experiment(cfg: dict[str, Any]) -> Path:
    seed = int(cfg["seed"])
    set_global_seed(seed)

    df = load_data(cfg["data"], seed)
    features: list[str] = cfg["data"]["features"]
    target: str = cfg["data"]["target"]
    leaked = {"capacity_ah", target} & set(features)
    if leaked:
        raise ValueError(f"Hedef sızıntısı: {sorted(leaked)} öznitelik olarak kullanılamaz.")

    assignment = cell_holdout_split(df, cfg["split"]["test_fraction"], seed)
    parts = apply_split(df, assignment)

    with ExperimentRun(cfg, output_root=cfg["output"]["root"]) as run:
        run.log_data_hash(hash_dataframe(df))
        run.log_split_id(split_id(assignment))

        model = build_model(cfg["model"]["name"], cfg["model"].get("params"), seed)
        model.fit(parts["train"][features], parts["train"][target])

        test = parts["test"]
        y_pred = model.predict(test[features])
        run.log_metrics({"test": regression_metrics(test[target], y_pred)})
        run.log_predictions(
            pd.DataFrame(
                {
                    "dataset": test["dataset"],
                    "cell_id": test["cell_id"],
                    "cycle": test["cycle"],
                    "split": "test",
                    "y_true": test[target],
                    "y_pred": y_pred,
                }
            )
        )
    return run.dir
