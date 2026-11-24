import json
from pathlib import Path

import pandas as pd
import pytest
import yaml

from src.config import load_config, parse_override
from src.data.split import apply_split, cell_holdout_split
from src.data.synthetic import make_synthetic_cells
from src.pipeline import run_experiment
from src.utils.reproducibility import hash_dataframe, split_id

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "smoke.yaml"
# Belgelenen tekrar toleransı (docs/setup.md, Bölüm 6): CPU + scikit-learn için birebir aynı.
ATOL = 0.0


def _cfg(tmp_path, *extra):
    return load_config(CONFIG, [f"output.root={tmp_path.as_posix()}", *extra])


def test_smoke_run_writes_required_files(tmp_path):
    out = run_experiment(_cfg(tmp_path))
    for name in ("config.yaml", "metrics.json", "predictions.csv", "run_info.json"):
        assert (out / name).is_file(), name

    info = json.loads((out / "run_info.json").read_text(encoding="utf-8"))
    for key in ("experiment_id", "seed", "git", "data_hash", "split_id", "model",
                "duration_s", "device", "packages"):
        assert key in info, key
    assert info["status"] == "completed"
    assert info["data_hash"] and info["split_id"]

    metrics = json.loads((out / "metrics.json").read_text(encoding="utf-8"))
    assert metrics["test"]["rmse"] >= 0
    preds = pd.read_csv(out / "predictions.csv")
    assert {"cell_id", "y_true", "y_pred"} <= set(preds.columns)
    assert yaml.safe_load((out / "config.yaml").read_text(encoding="utf-8"))["seed"] == 42


def test_same_seed_and_config_reproduce(tmp_path):
    a = run_experiment(_cfg(tmp_path / "a"))
    b = run_experiment(_cfg(tmp_path / "b"))
    ia = json.loads((a / "run_info.json").read_text(encoding="utf-8"))
    ib = json.loads((b / "run_info.json").read_text(encoding="utf-8"))
    assert ia["data_hash"] == ib["data_hash"]
    assert ia["split_id"] == ib["split_id"]
    pa, pb = pd.read_csv(a / "predictions.csv"), pd.read_csv(b / "predictions.csv")
    pd.testing.assert_frame_equal(pa, pb, check_exact=ATOL == 0.0, atol=ATOL)


def test_different_seed_changes_data(tmp_path):
    a = run_experiment(_cfg(tmp_path / "a"))
    b = run_experiment(_cfg(tmp_path / "b", "seed=7"))
    ia = json.loads((a / "run_info.json").read_text(encoding="utf-8"))
    ib = json.loads((b / "run_info.json").read_text(encoding="utf-8"))
    assert ia["data_hash"] != ib["data_hash"]


def test_cell_split_has_no_leakage():
    df = make_synthetic_cells(n_cells=10, max_cycles=50, seed=1)
    assignment = cell_holdout_split(df, 0.3, seed=1)
    parts = apply_split(df, assignment)
    assert not set(parts["train"].cell_id) & set(parts["test"].cell_id)
    assert len(parts["train"]) + len(parts["test"]) == len(df)


def test_split_id_and_hash_are_order_independent():
    df = make_synthetic_cells(n_cells=4, max_cycles=30, seed=3)
    assert hash_dataframe(df) == hash_dataframe(df.copy())
    assert split_id({"train": ["b", "a"], "test": ["c"]}) == split_id({"test": ["c"], "train": ["a", "b"]})


def test_target_leakage_is_rejected(tmp_path):
    cfg = _cfg(tmp_path, "data.features=[capacity_ah, discharge_v_mean]")
    with pytest.raises(ValueError, match="sızıntı"):
        run_experiment(cfg)


def test_parse_override_nested():
    assert parse_override("model.params.alpha=0.5") == {"model": {"params": {"alpha": 0.5}}}
