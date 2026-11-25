"""Az hedef verisiyle uyarlama (#17): ayrık hücreler, bütçe kaydı, kazanç ve negatif transfer."""

from __future__ import annotations

import pandas as pd

from src.adaptation import run
from tests.test_benchmark import store  # noqa: F401  (fixture)


def test_adaptation_cells_disjoint_and_budget_recorded(store, tmp_path):  # noqa: F811
    t = run(store, tmp_path, budgets=(1, 2), repeats=2)
    ok = t[t.status == "ok"]
    assert set(ok.budget_cells) == {1, 2} and set(ok.task) == {"soh", "rul"}
    tgt_cells = store.cells.groupby("dataset_id").cell_id.nunique()
    for r in ok.itertuples():
        adapt = r.adapt_cells.split(";")
        assert len(adapt) == r.budget_cells and r.labelled_cycles > 0
        target = r.scenario.split("→")[1]
        assert r.n_test_cells <= tgt_cells[target] - r.budget_cells  # uyarlama hücreleri testte değil
    assert (ok.transfer_gain == ok.mae_zero_shot - ok.mae_source_plus_target).all()
    s = pd.read_csv(tmp_path / "adaptation_summary.csv")
    assert {"negative_transfer_frac", "mae_target_only", "labelled_cycles"} <= set(s.columns)
    assert "negatif transfer" in (tmp_path / "summary.md").read_text(encoding="utf-8")
