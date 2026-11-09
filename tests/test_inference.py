import tempfile
import unittest
from pathlib import Path
import numpy as np
from battery.inference import train_demo, predict
from battery.schema import FEATURES
from test_core import fixture


class InferenceTests(unittest.TestCase):
    def test_roundtrip_and_invalid_uploads(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            frame = fixture().assign(dataset_id="NASA")
            frame.to_csv(root / "cycles.csv", index=False)
            train_demo(root / "cycles.csv", root / "model")
            sample = frame[FEATURES].iloc[:1]
            first = predict(sample, root / "model", "soh_pct")
            second = predict(sample, root / "model", "soh_pct")
            np.testing.assert_array_equal(first.soh_pct, second.soh_pct)
            with self.assertRaises(ValueError):
                predict(sample.drop(columns="cycle_index"), root / "model", "soh_pct")
            with self.assertRaises(ValueError):
                predict(sample.assign(cycle_index=99999), root / "model", "soh_pct")
            with self.assertRaises(ValueError):
                predict(sample.assign(charge_duration_s=np.nan), root / "model", "soh_pct")
