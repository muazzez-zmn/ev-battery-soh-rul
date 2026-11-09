import tempfile
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.io import savemat
from battery.schema import FEATURES, validate_cycles, cell_groups
from battery.targets import add_targets
from battery.nasa import read_cell, charge_features
from battery.metrics import score_predictions
from battery.models import make_model
from battery.experiment import run


def fixture():
    return pd.DataFrame([{"dataset_id": "test", "cell_id": cell, "cycle_index": i+1,
                          "capacity_Ah": q, "nominal_capacity_Ah": 2.,
                          **{f: float(i+1) for f in FEATURES[1:]}}
                         for cell in ["a", "b", "c"] for i, q in enumerate([2., 1.8, 1.6, 1.5])])


class CoreTests(unittest.TestCase):
    def test_first_crossing_and_post_eol_exclusion(self):
        df = add_targets(fixture())
        self.assertEqual(df.loc[df.cell_id == "a", "soh_pct"].tolist(), [100., 90., 80., 75.])
        self.assertEqual(df.loc[df.cell_id == "a", "rul_cycles"].iloc[:2].tolist(), [2., 1.])
        self.assertTrue(df.loc[df.cycle_index >= 3, "rul_cycles"].isna().all())

    def test_censoring_is_not_last_observation_eol(self):
        raw = fixture()
        raw.loc[raw.cell_id == "b", "capacity_Ah"] = 1.9
        df = add_targets(raw)
        self.assertTrue(df.loc[df.cell_id == "b", "censored"].all())
        self.assertTrue(df.loc[df.cell_id == "b", "rul_cycles"].isna().all())

    def test_recovery_does_not_redefine_first_crossing(self):
        raw = fixture()
        raw.loc[raw.cycle_index == 4, "capacity_Ah"] = 1.9
        self.assertTrue((add_targets(raw).eol_cycle == 3).all())

    def test_schema_rejects_bad_units_and_duplicates(self):
        with self.assertRaises(ValueError):
            validate_cycles(pd.concat([fixture(), fixture()]))
        raw = fixture()
        raw.loc[0, "nominal_capacity_Ah"] = 0
        with self.assertRaises(ValueError):
            validate_cycles(raw)

    def test_cell_identity_includes_dataset(self):
        df = pd.DataFrame({"dataset_id": ["A", "B"], "cell_id": ["1", "1"]})
        self.assertEqual(len(set(cell_groups(df))), 2)

    def test_target_columns_never_enter_features(self):
        self.assertFalse(set(FEATURES) & {"capacity_Ah", "soh_pct", "rul_cycles", "eol_cycle", "censored"})

    def test_charge_time_validation(self):
        with self.assertRaises(ValueError):
            charge_features({"Time": [2, 1], "Voltage_measured": [3, 4],
                             "Current_measured": [1, 1], "Temperature_measured": [25, 26]})

    def test_nasa_mapping_does_not_reuse_charge(self):
        charge = {"type": "charge", "data": {"Time": [0., 10.], "Voltage_measured": [3., 4.],
                  "Current_measured": [1., 1.], "Temperature_measured": [25., 26.]}}
        discharge = {"type": "discharge", "data": {"Capacity": 1.8}}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "B0005.mat"
            savemat(path, {"B0005": {"cycle": np.array([charge, discharge, discharge], dtype=object)}})
            df, quality = read_cell(path)
        self.assertEqual(df.charge_available.tolist(), [True, False])
        self.assertTrue(np.isnan(df.charge_duration_s.iloc[1]))
        self.assertEqual(len(quality), 1)

    def test_imputer_uses_training_only(self):
        model = make_model("rf", 1)
        model.fit(np.array([[1., np.nan], [3., 8.]]), [1., 2.])
        before = model.steps[0][1].statistics_.copy()
        model.predict(np.array([[100000., -1000.]]))
        np.testing.assert_equal(model.steps[0][1].statistics_, before)

    def test_macro_score_does_not_overweight_long_cells(self):
        df = pd.DataFrame({"dataset_id": ["A"]*4, "cell_id": ["a", "b", "b", "b"],
                           "truth": [0.]*4, "prediction": [4., 0., 0., 0.]})
        result, _ = score_predictions(df)
        self.assertEqual(result["macro_mae"], 2.)
        self.assertEqual(result["micro_mae"], 1.)

    def test_end_to_end_and_split_disjointness(self):
        import json
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            fixture().to_csv(path / "input.csv", index=False)
            scores = run(path / "input.csv", path / "run", ["mean"], [42])
            self.assertEqual(set(scores.target), {"soh_pct", "rul_cycles"})
            for split in json.loads((path / "run/splits.json").read_text()):
                self.assertFalse(set(split["train_cells"]) & set(split["test_cells"]))
            with self.assertRaises(ValueError):
                run(path / "input.csv", path / "run", ["mean"], [42])


if __name__ == "__main__":
    unittest.main()
