"""Hücre bazlı eğitim/test ayrımı.

Aynı ``cell_id``'ye ait satırlar asla farklı bölümlere düşmez. Ayrıntılı ve
sızıntısız deney protokolü #9 kapsamında genişletilecektir.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def cell_holdout_split(
    df: pd.DataFrame, test_fraction: float, seed: int, group_col: str = "cell_id"
) -> dict[str, list[str]]:
    cells = np.array(sorted(df[group_col].unique()))
    if len(cells) < 2:
        raise ValueError("Hücre bazlı ayrım için en az 2 hücre gerekir.")
    n_test = max(1, int(round(len(cells) * test_fraction)))
    rng = np.random.default_rng(seed)
    test = sorted(rng.choice(cells, size=n_test, replace=False).tolist())
    train = sorted(set(cells.tolist()) - set(test))
    return {"train": train, "test": test}


def apply_split(
    df: pd.DataFrame, assignment: dict[str, list[str]], group_col: str = "cell_id"
) -> dict[str, pd.DataFrame]:
    parts = {k: df[df[group_col].isin(v)].reset_index(drop=True) for k, v in assignment.items()}
    seen: set[str] = set()
    for k, v in assignment.items():
        overlap = seen & set(v)
        if overlap:
            raise AssertionError(f"Hücre sızıntısı: {sorted(overlap)} birden fazla bölümde.")
        seen |= set(v)
    return parts
