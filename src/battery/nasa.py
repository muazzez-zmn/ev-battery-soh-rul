"""Adapter for NASA's original MAT cycle records (not community CSV copies)."""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd
from scipy.io import loadmat
from .schema import FEATURES, validate_cycles

PILOT_CELLS = ("B0005", "B0006", "B0007", "B0018")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def charge_features(data):
    names = ["Time", "Voltage_measured", "Current_measured", "Temperature_measured"]
    arrays = [np.asarray(data.get(n, []), dtype=float).reshape(-1) for n in names]
    if len(set(map(len, arrays))) != 1 or len(arrays[0]) < 2:
        raise ValueError("Şarj dizilerinin uzunluğu tutarsız veya yetersiz")
    t, v, current, temp = arrays
    if not all(np.isfinite(a).all() for a in arrays) or (np.diff(t) < 0).any():
        raise ValueError("Geçersiz şarj ölçümü veya geriye giden zaman")
    return dict(zip(FEATURES[1:], [float(t[-1]-t[0]), float(v.mean()),
                    float(v.std()), float(np.abs(current).mean()), float(temp.max())]))


def read_cell(path: Path):
    if path.stem not in PILOT_CELLS:
        raise ValueError("İlk sürüm yalnız B0005/6/7/18 için 2 Ah nominal kapasiteyi doğrular")
    raw = loadmat(path, simplify_cells=True)[path.stem]
    records = raw["cycle"]
    if isinstance(records, dict):
        records = [records]
    rows, problems = [], []
    pending, charge_record = None, None
    count = 0
    for index, record in enumerate(records, start=1):
        kind = str(record["type"])
        if kind == "charge":
            pending = None
            charge_record = index
            try:
                pending = charge_features(record["data"])
            except ValueError as exc:
                problems.append({"cell_id": path.stem, "record": index, "reason": str(exc)})
        elif kind == "discharge":
            count += 1
            capacity = float(np.asarray(record["data"]["Capacity"]).reshape(-1)[0])
            if not np.isfinite(capacity) or capacity <= 0:
                raise ValueError(f"{path.stem} / {index}: geçersiz kapasite")
            if pending is None:
                problems.append({"cell_id": path.stem, "record": index, "reason": "Geçerli önceki şarj yok"})
            rows.append({"dataset_id": "NASA", "cell_id": path.stem,
                         "cycle_index": count, "source_record_id": index,
                         "charge_record_id": charge_record, "capacity_Ah": capacity,
                         "nominal_capacity_Ah": 2.0, "chemistry": "unverified",
                         "source_file": path.name, "charge_available": pending is not None,
                         **(pending or {})})
            # A charge record may not be silently reused for another discharge.
            pending, charge_record = None, None
    return validate_cycles(pd.DataFrame(rows)), problems


def prepare(input_dir, output_dir):
    root, out = Path(input_dir), Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    frames, manifests, problems = [], [], []
    for cell in PILOT_CELLS:
        paths = list(root.rglob(cell + ".mat"))
        if len(paths) != 1:
            raise ValueError(f"{cell} için tam bir dosya bekleniyor; bulunan: {len(paths)}")
        frame, quality = read_cell(paths[0])
        frames.append(frame)
        problems.extend(quality)
        manifests.append({"cell_id": cell, "filename": paths[0].name,
                          "sha256": sha256(paths[0]), "bytes": paths[0].stat().st_size,
                          "discharge_cycles": len(frame)})
    df = validate_cycles(pd.concat(frames, ignore_index=True))
    df.to_csv(out / "cycles.csv", index=False)
    (out / "manifest.json").write_text(json.dumps(manifests, indent=2), encoding="utf-8")
    (out / "quality.json").write_text(json.dumps(problems, indent=2, ensure_ascii=False), encoding="utf-8")
    return df
