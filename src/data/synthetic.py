"""Smoke testleri için sentetik batarya döngü verisi.

Bu veri yalnızca altyapıyı uçtan uca sınamak içindir; fiziksel bir model değildir
ve hiçbir bilimsel sonuç için kullanılmaz.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def make_synthetic_cells(
    n_cells: int = 12,
    max_cycles: int = 300,
    nominal_capacity_ah: float = 1.1,
    seed: int = 0,
) -> pd.DataFrame:
    """Hücre başına döngü satırları üretir.

    Sütunlar: dataset, cell_id, cycle, capacity_ah, soh ve dört basit öznitelik.
    Kapasite, hücreye özgü hızla üstel/doğrusal karışık biçimde azalır.
    """
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n_cells):
        n_cyc = int(rng.integers(max_cycles // 2, max_cycles + 1))
        cycles = np.arange(1, n_cyc + 1)
        k_lin = rng.uniform(4e-4, 1.2e-3)
        k_exp = rng.uniform(1e-3, 4e-3)
        fade = k_lin * cycles + 0.05 * (np.exp(k_exp * cycles) - 1) / (np.exp(k_exp * n_cyc) - 1)
        soh = np.clip(1.0 - fade + rng.normal(0, 0.003, n_cyc), 0.4, 1.02)
        ir = 0.020 + 0.03 * (1 - soh) + rng.normal(0, 5e-4, n_cyc)
        rows.append(
            pd.DataFrame(
                {
                    "dataset": "synthetic",
                    "cell_id": f"SYN{i:03d}",
                    "cycle": cycles,
                    "capacity_ah": soh * nominal_capacity_ah,
                    "soh": soh,
                    "internal_resistance_ohm": ir,
                    "discharge_v_mean": 3.30 - 0.4 * (1 - soh) + rng.normal(0, 3e-3, n_cyc),
                    "temperature_max_c": 30 + 6 * (1 - soh) + rng.normal(0, 0.3, n_cyc),
                    "charge_time_min": 60 * soh + rng.normal(0, 0.5, n_cyc),
                }
            )
        )
    return pd.concat(rows, ignore_index=True)
