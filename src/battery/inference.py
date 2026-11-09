"""Trusted local model bundles only. User-provided model files are never loaded."""
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
from .schema import FEATURES, cell_groups
from .targets import add_targets
from .models import make_model
from .nasa import sha256


def train_demo(csv_path, output_dir):
    out = Path(output_dir)
    if out.exists() and any(out.iterdir()):
        raise ValueError("Model çıktı klasörü boş olmalı")
    df = add_targets(pd.read_csv(csv_path))
    if set(df.dataset_id) != {"NASA"}:
        raise ValueError("Bu demo yalnız NASA pilotu içindir")
    out.mkdir(parents=True, exist_ok=True)
    metadata = {"version": "0.1.0", "dataset": "NASA", "q_ref_Ah": 2., "threshold_pct": 80.,
                "features": FEATURES, "training_data_sha256": sha256(csv_path),
                "note": "All eligible pilot cells used for demo fit; not an evaluation model.", "targets": {}}
    for target in ("soh_pct", "rul_cycles"):
        part = df.loc[df[target].notna() & df[FEATURES].notna().all(axis=1)]
        if len(set(cell_groups(part))) < 3:
            raise ValueError("Demo eğitimi için en az üç uygun hücre gerekli")
        model = make_model("rf", 42)
        groups = cell_groups(part)
        counts = pd.Series(groups).value_counts()
        weights = np.array([1/counts[g] for g in groups])
        weights *= len(weights)/weights.sum()
        model.fit(part[FEATURES], part[target], randomforestregressor__sample_weight=weights)
        joblib.dump(model, out / (target + ".joblib"))
        metadata["targets"][target] = {"min": part[FEATURES].min().to_dict(),
                                       "max": part[FEATURES].max().to_dict(), "n": len(part)}
    (out / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


def validate_input(frame, bounds):
    if frame.empty or len(frame) > 5000:
        raise ValueError("1–5000 satır yükleyin")
    missing = set(FEATURES) - set(frame.columns)
    if missing:
        raise ValueError(f"Eksik kolonlar: {sorted(missing)}")
    x = frame[FEATURES].apply(pd.to_numeric, errors="raise")
    if not np.isfinite(x).all().all():
        raise ValueError("Girdiler sayısal, sonlu ve eksiksiz olmalı")
    if (x.cycle_index <= 0).any() or (x.cycle_index % 1 != 0).any():
        raise ValueError("Döngü indeksi pozitif tam sayı olmalı")
    for col in FEATURES:
        if ((x[col] < bounds["min"][col]) | (x[col] > bounds["max"][col])).any():
            raise ValueError(f"{col}: NASA eğitim aralığı dışında; bu demo tahmin üretmiyor")
    return x


def predict(frame, model_dir, target):
    if target not in ("soh_pct", "rul_cycles"):
        raise ValueError("Desteklenmeyen hedef")
    root = Path(model_dir)
    meta = json.loads((root / "metadata.json").read_text(encoding="utf-8"))
    if meta["version"] != "0.1.0" or meta["features"] != FEATURES:
        raise ValueError("Model sürümü/özellik sırası uyumsuz")
    x = validate_input(frame, meta["targets"][target])
    model = joblib.load(root / (target + ".joblib"))
    result = frame.copy()
    result[target] = model.predict(x)
    return result
