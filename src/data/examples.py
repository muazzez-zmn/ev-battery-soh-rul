"""Şemanın örnek kayıtları.

Her veri setinin ortak şemada nasıl temsil edileceğini gösteren küçük, elle yazılmış
kayıtlar. **Sayısal değerler açıklayıcıdır, gerçek ölçüm değildir.** Gerçek değerler
adaptörler (#5–#7) tarafından üretilecektir.

``python -m src.data.examples docs/examples`` ile CSV olarak yazılır.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.schema import TABLES, CellBundle, QualityFlag, conform

UTC = "UTC"


def example_bundle() -> CellBundle:
    cells = pd.DataFrame(
        [
            # NASA: katot kimyası kaynakta yok → null; protokol README'den
            dict(dataset_id="nasa", cell_id="B0005", chemistry=None, nominal_capacity_Ah=2.0,
                 form_factor="cylindrical_18650", manufacturer_model=None, batch_id="BatteryAgingARC-FY08Q4",
                 protocol="cc_discharge_2A", ambient_temperature_C=None,
                 source_files="nasa_B0005", notes="Kaynak yalnızca 'oda sıcaklığı' diyor; sayısal değer bilinmiyor → null"),
            dict(dataset_id="calce", cell_id="CS2_35", chemistry="LCO", nominal_capacity_Ah=1.1,
                 form_factor="prismatic", manufacturer_model=None, batch_id=None,
                 protocol="cc_discharge_1C", ambient_temperature_C=None,
                 source_files="calce_CS2_35", notes=None),
            dict(dataset_id="severson", cell_id="EXAMPLE_BARCODE_01", chemistry="LFP", nominal_capacity_Ah=1.1,
                 form_factor="cylindrical_18650", manufacturer_model="A123 APR18650M1A", batch_id="2017-06-30",
                 protocol="fastcharge_5.4C(60%)-3C", ambient_temperature_C=30.0,
                 source_files="severson_2017-06-30", notes=None),
        ]
    )

    t0 = pd.Timestamp("2008-04-02 13:08:17", tz=UTC)
    cycles = pd.DataFrame(
        [
            dict(dataset_id="nasa", cell_id="B0005", cycle_index=1, source_cycle_id="discharge#1", cycle_type="discharge",
                 start_time_utc=t0, test_time_s=None, charge_capacity_Ah=None, discharge_capacity_Ah=1.856,
                 charge_time_s=None, discharge_time_s=3690.0, discharge_current_A=-2.0,
                 temperature_mean_C=32.6, temperature_max_C=38.9, ambient_temperature_C=None, quality_flag=int(QualityFlag.OK)),
            dict(dataset_id="nasa", cell_id="B0005", cycle_index=2, source_cycle_id="discharge#2", cycle_type="discharge",
                 start_time_utc=t0 + pd.Timedelta(hours=4), test_time_s=None, charge_capacity_Ah=None, discharge_capacity_Ah=1.846,
                 charge_time_s=None, discharge_time_s=3672.0, discharge_current_A=-2.0,
                 temperature_mean_C=32.4, temperature_max_C=39.0, ambient_temperature_C=None, quality_flag=int(QualityFlag.OK)),
            dict(dataset_id="calce", cell_id="CS2_35", cycle_index=1, source_cycle_id="CS2_35_8_17_10.xlsx:Cycle_Index=1", cycle_type="cycle",
                 start_time_utc=None, test_time_s=0.0, charge_capacity_Ah=1.127, discharge_capacity_Ah=1.126,
                 charge_time_s=4480.0, discharge_time_s=3650.0, discharge_current_A=-1.1,
                 temperature_mean_C=None, temperature_max_C=None, ambient_temperature_C=None,
                 quality_flag=int(QualityFlag.NON_AGING)),
            dict(dataset_id="severson", cell_id="EXAMPLE_BARCODE_01", cycle_index=1, source_cycle_id="2", cycle_type="cycle",
                 start_time_utc=None, test_time_s=0.0, charge_capacity_Ah=1.071, discharge_capacity_Ah=1.069,
                 charge_time_s=600.0, discharge_time_s=880.0, discharge_current_A=-4.4,
                 temperature_mean_C=31.5, temperature_max_C=35.2, ambient_temperature_C=30.0,
                 quality_flag=int(QualityFlag.OK)),
        ]
    )
    n = 4
    ts = pd.DataFrame(
        dict(dataset_id="severson", cell_id="EXAMPLE_BARCODE_01", cycle_index=1, sample_index=np.arange(2 * n),
             elapsed_time_s=[0.0, 200.0, 400.0, 600.0, 900.0, 1100.0, 1300.0, 1480.0],
             voltage_V=[3.05, 3.38, 3.47, 3.60, 3.25, 3.12, 2.95, 2.00],
             current_A=[5.94, 5.94, 3.30, 1.10, -4.4, -4.4, -4.4, -4.4],
             temperature_C=[30.4, 32.0, 33.1, 33.4, 33.0, 34.2, 35.0, 35.2],
             step_type=["charge"] * n + ["discharge"] * n,
             charge_capacity_Ah=[0.0, 0.33, 0.66, 1.071, 1.071, 1.071, 1.071, 1.071],
             discharge_capacity_Ah=[0.0, 0.0, 0.0, 0.0, 0.0, 0.24, 0.49, 1.069])
    )
    resistance = pd.DataFrame(
        [
            # Severson: DC darbe direnci (80% SOC, ±3,6C, 30 ms)
            dict(dataset_id="severson", cell_id="EXAMPLE_BARCODE_01", cycle_index=1, measurement_id=0, method="dc_pulse",
                 value_Ohm=0.0168, frequency_Hz=None, soc_pct=80.0, pulse_width_s=0.030, measured_at_utc=None),
            # NASA: EIS'ten kestirilen Re ve Rct ayrı satırlarda; DC direnci ile aynı sütunda birleşmez
            dict(dataset_id="nasa", cell_id="B0005", cycle_index=1, measurement_id=0, method="eis_re",
                 value_Ohm=0.0446, frequency_Hz=None, soc_pct=None, pulse_width_s=None, measured_at_utc=t0 - pd.Timedelta(hours=1)),
            dict(dataset_id="nasa", cell_id="B0005", cycle_index=1, measurement_id=0, method="eis_rct",
                 value_Ohm=0.0697, frequency_Hz=None, soc_pct=None, pulse_width_s=None, measured_at_utc=t0 - pd.Timedelta(hours=1)),
        ]
    )
    resistance["measured_at_utc"] = pd.to_datetime(resistance["measured_at_utc"], utc=True)
    cycles["start_time_utc"] = pd.to_datetime(cycles["start_time_utc"], utc=True)
    return CellBundle(
        cells=conform(cells, TABLES["cells"]),
        cycles=conform(cycles, TABLES["cycles"]),
        timeseries=conform(ts, TABLES["timeseries"]),
        resistance=conform(resistance, TABLES["resistance"]),
    )


def write_examples(out_dir: str | Path) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, df in example_bundle().tables().items():
        df.to_csv(out / f"{name}.csv", index=False)


if __name__ == "__main__":
    write_examples(sys.argv[1] if len(sys.argv) > 1 else "docs/examples")
