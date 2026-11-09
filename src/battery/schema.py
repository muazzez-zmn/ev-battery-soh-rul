"""One row per discharge, with features from its preceding charge only."""
import numpy as np
import pandas as pd

KEY = ["dataset_id", "cell_id"]
FEATURES = ["cycle_index", "charge_duration_s", "charge_voltage_mean_V",
            "charge_voltage_std_V", "charge_current_mean_A", "charge_temp_max_C"]
REQUIRED = KEY + ["cycle_index", "capacity_Ah", "nominal_capacity_Ah"]


def validate_cycles(frame: pd.DataFrame) -> pd.DataFrame:
    missing = set(REQUIRED) - set(frame.columns)
    if missing:
        raise ValueError(f"Eksik kolonlar: {sorted(missing)}")
    df = frame.copy()
    if df[KEY].isna().any().any() or df[KEY].astype(str).apply(lambda s: s.str.strip().eq("")).any().any():
        raise ValueError("Veri seti ve hücre kimliği boş olamaz")
    for col in ["cycle_index", "capacity_Ah", "nominal_capacity_Ah"]:
        df[col] = pd.to_numeric(df[col], errors="raise")
        if not np.isfinite(df[col]).all() or (df[col] <= 0).any():
            raise ValueError(f"{col} sonlu ve pozitif olmalı")
    if (df.cycle_index % 1 != 0).any():
        raise ValueError("Döngü indeksi tam sayı olmalı")
    if df.duplicated(KEY + ["cycle_index"]).any():
        raise ValueError("Yinelenen hücre/döngü anahtarı")
    if (df.groupby(KEY).nominal_capacity_Ah.nunique() != 1).any():
        raise ValueError("Nominal kapasite hücre içinde sabit olmalı")
    for col in FEATURES[1:]:
        if col not in df:
            df[col] = np.nan
        df[col] = pd.to_numeric(df[col], errors="raise")
        if np.isinf(df[col]).any():
            raise ValueError(f"{col} sonsuz olamaz")
    if (df.charge_duration_s.dropna() < 0).any():
        raise ValueError("Şarj süresi negatif olamaz")
    return df.sort_values(KEY + ["cycle_index"]).reset_index(drop=True)


def cell_groups(df: pd.DataFrame) -> np.ndarray:
    # Tuples avoid collisions between a dataset's and another dataset's cell IDs.
    return np.array([repr(tuple(row)) for row in df[KEY].to_numpy()])
