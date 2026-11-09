"""Targets are isolated from features. Unobserved EOL is right-censored."""
import numpy as np
import pandas as pd
from .schema import KEY, validate_cycles


def add_targets(frame: pd.DataFrame, threshold: float = 80.0) -> pd.DataFrame:
    if not 0 < threshold < 100:
        raise ValueError("EOL eşiği 0 ile 100 arasında olmalı")
    df = validate_cycles(frame)
    df["soh_pct"] = 100 * df.capacity_Ah / df.nominal_capacity_Ah
    df["eol_cycle"] = np.nan
    df["rul_cycles"] = np.nan
    df["censored"] = True
    for _, cell in df.groupby(KEY, sort=False):
        crossing = cell.loc[cell.soh_pct <= threshold, "cycle_index"]
        if not crossing.empty:
            eol = int(crossing.iloc[0])
            df.loc[cell.index, "eol_cycle"] = eol
            df.loc[cell.index, "censored"] = False
            at_risk = cell.index[cell.cycle_index < eol]
            df.loc[at_risk, "rul_cycles"] = eol - df.loc[at_risk, "cycle_index"]
    return df
