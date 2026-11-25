"""Sentetik veri için başvuru adaptörü.

Gerçek adaptörlerin (#5–#7) izleyeceği kalıbı gösterir ve testlerde kullanılır.
Üretilen değerler fiziksel bir model değildir.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.data.adapters.base import BaseAdapter
from src.data.schema import CellBundle, QualityFlag
from src.data.synthetic import make_synthetic_cells


class SyntheticAdapter(BaseAdapter):
    dataset_id = "synthetic"

    def __init__(self, n_cells: int = 4, max_cycles: int = 60, seed: int = 0, samples_per_step: int = 20):
        super().__init__(None)
        self.n_cells, self.max_cycles, self.seed, self.samples = n_cells, max_cycles, seed, samples_per_step

    def _read(self, include_timeseries: bool) -> CellBundle:
        flat = make_synthetic_cells(n_cells=self.n_cells, max_cycles=self.max_cycles, seed=self.seed)
        nominal = 1.1
        cells = pd.DataFrame(
            {
                "dataset_id": self.dataset_id,
                "cell_id": sorted(flat["cell_id"].unique()),
                "chemistry": None,  # sentetik veride kimya yoktur → null
                "nominal_capacity_Ah": nominal,
                "form_factor": None,
                "manufacturer_model": None,
                "batch_id": "synthetic",
                "protocol": "cc_discharge_1C",
                "ambient_temperature_C": 30.0,
                "source_files": "synthetic",
                "notes": "Sentetik; bilimsel sonuç için kullanılmaz",
            }
        )
        cycles = pd.DataFrame(
            {
                "dataset_id": self.dataset_id,
                "cell_id": flat["cell_id"],
                "cycle_index": flat["cycle"].astype("int64"),
                "source_cycle_id": flat["cycle"].astype(str),
                "cycle_type": "cycle",
                "test_time_s": (flat["cycle"] - 1) * 7200.0,
                "charge_capacity_Ah": flat["capacity_ah"] * 1.001,
                "discharge_capacity_Ah": flat["capacity_ah"],
                "charge_time_s": flat["charge_time_min"] * 60.0,
                "discharge_time_s": flat["capacity_ah"] / nominal * 3600.0,
                "discharge_current_A": -nominal,
                "temperature_mean_C": flat["temperature_max_c"] - 2.0,
                "temperature_max_C": flat["temperature_max_c"],
                "quality_flag": int(QualityFlag.OK),
            }
        )
        resistance = pd.DataFrame(
            {
                "dataset_id": self.dataset_id,
                "cell_id": flat["cell_id"],
                "cycle_index": flat["cycle"].astype("int64"),
                "measurement_id": 0,
                "method": "dc_pulse",
                "value_Ohm": flat["internal_resistance_ohm"],
                "soc_pct": 80.0,
                "pulse_width_s": 0.03,
            }
        )
        ts = self._timeseries(cycles) if include_timeseries else None
        return CellBundle(cells=cells, cycles=cycles, timeseries=ts, resistance=resistance)

    def _timeseries(self, cycles: pd.DataFrame) -> pd.DataFrame:
        n = self.samples
        parts = []
        for row in cycles.itertuples(index=False):
            t_c = np.linspace(0, row.charge_time_s, n)
            t_d = row.charge_time_s + 600 + np.linspace(0, row.discharge_time_s, n)
            q_c = np.linspace(0, row.charge_capacity_Ah, n)
            q_d = np.linspace(0, row.discharge_capacity_Ah, n)
            parts.append(
                pd.DataFrame(
                    {
                        "dataset_id": row.dataset_id,
                        "cell_id": row.cell_id,
                        "cycle_index": row.cycle_index,
                        "elapsed_time_s": np.r_[t_c, t_d],
                        "voltage_V": np.r_[np.linspace(3.0, 3.6, n), np.linspace(3.3, 2.0, n)],
                        "current_A": np.r_[np.full(n, 1.1), np.full(n, row.discharge_current_A)],
                        "temperature_C": row.temperature_mean_C,
                        "step_type": ["charge"] * n + ["discharge"] * n,
                        "charge_capacity_Ah": np.r_[q_c, np.full(n, row.charge_capacity_Ah)],
                        "discharge_capacity_Ah": np.r_[np.zeros(n), q_d],
                    }
                )
            )
        ts = pd.concat(parts, ignore_index=True)
        ts["sample_index"] = ts.groupby(["cell_id", "cycle_index"]).cumcount()
        return ts
