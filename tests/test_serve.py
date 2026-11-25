"""Tahmin servisi (#19): paket, girdi sözleşmesi, alan dışı uyarıları, çevrimdışı = API eşitliği."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.data.adapters.synthetic import SyntheticAdapter
from src.features.build import write_feature_store
from src.serve.package import build_package, load_package
from src.serve.predictor import InputError, predict, validate_input
from src.targets import TargetConfig


@pytest.fixture(scope="module")
def packages(tmp_path_factory):
    import src.benchmark as bm

    d = tmp_path_factory.mktemp("store")
    b = SyntheticAdapter(n_cells=10, max_cycles=260, seed=4).load()
    b.cells["chemistry"] = "LCO"
    write_feature_store(b, d, TargetConfig())
    store = bm.Store.load(d)
    out = tmp_path_factory.mktemp("pkg")
    pk = {}
    for task, fset in (("soh", "common"), ("rul", "history")):
        pk[task] = load_package(build_package(store, task, "ridge", fset, out))
    pk["_dir"] = out
    pk["_cycles"] = b.cycles[b.cycles.cell_id == b.cells.cell_id.iloc[0]]
    pk["_nominal"] = float(b.cells.nominal_capacity_Ah.iloc[0])
    return pk


def _rows(pk, n=60, cap=True):
    c = pk["_cycles"].head(n)
    cols = ["cycle_index", "charge_time_s"] + (["discharge_capacity_Ah"] if cap else [])
    return c[cols].reset_index(drop=True)


def test_package_records_contract(packages):
    meta = packages["soh"]["meta"]
    for k in ("version", "features", "target_config", "training_domain", "min_history_cycles", "internal_validation"):
        assert k in meta
    assert meta["version"].startswith("soh-ridge-common-") and meta["training_domain"]["chemistry"] == ["LCO"]
    assert not any(f.startswith("discharge_capacity_Ah") for f in meta["features"])


def test_predict_returns_version_units_and_suitability(packages):
    pk = {k: packages[k] for k in ("soh", "rul")}
    r = predict(pk, _rows(packages), packages["_nominal"], "LCO")
    soh, rul = r["results"]["soh_pct"], r["results"]["rul_cycles"]
    assert 50 < soh["value"] < 110 and rul["value"] >= 0
    assert soh["model_version"] == packages["soh"]["meta"]["version"] and "SOH" in soh["unit"]
    assert "suitability" in soh and "confidence" not in str(r).lower()  # uydurma güven yüzdesi yok


def test_rul_needs_capacity_history_and_soh_needs_min_history(packages):
    pk = {k: packages[k] for k in ("soh", "rul")}
    r = predict(pk, _rows(packages, cap=False), packages["_nominal"], "LCO")
    assert r["results"]["rul_cycles"]["value"] is None and "kapasite" in r["results"]["rul_cycles"]["reason"]
    assert r["results"]["soh_pct"]["value"] is not None
    short = predict(pk, _rows(packages, n=3), packages["_nominal"], "LCO")
    assert short["results"]["soh_pct"]["value"] is None and "yetersiz geçmiş" in short["results"]["soh_pct"]["reason"]


def test_out_of_domain_warnings(packages):
    pk = {"soh": packages["soh"]}
    rows = _rows(packages)
    rows.loc[rows.index[-1], "charge_time_s"] *= 4  # şarj süresi oranı eğitim aralığının çok dışında
    r = predict(pk, rows, packages["_nominal"], "LFP")
    s = r["results"]["soh_pct"]["suitability"]
    assert not s["ok"] and any("kimya" in w for w in s["warnings"]) and s["out_of_domain_features"]


@pytest.mark.parametrize("mutate, msg", [
    (lambda d: d.drop(columns=["charge_time_s"]), "zorunlu sütun"),
    (lambda d: d.iloc[::-1], "kesin artan"),
    (lambda d: d.assign(charge_time_s=d.charge_time_s / 3600), "aralığı dışında"),
    (lambda d: d.assign(extra=1), "tanınmayan sütun"),
    (lambda d: d.assign(cycle_index=d.cycle_index + 0.5), "tam sayı"),
])
def test_invalid_inputs_rejected(packages, mutate, msg):
    with pytest.raises(InputError, match=msg):
        validate_input(mutate(_rows(packages)), packages["_nominal"])
    with pytest.raises(InputError, match="nominal_capacity_Ah"):
        validate_input(_rows(packages), 0)


def test_api_matches_offline_and_handles_bad_requests(packages):
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient

    from app.api import create_app

    client = TestClient(create_app(packages["_dir"]))
    assert client.get("/health").json() == {"status": "ok", "tasks": ["rul", "soh"]}
    assert client.get("/models").json()["soh"]["version"] == packages["soh"]["meta"]["version"]
    rows = _rows(packages)
    body = {"nominal_capacity_Ah": packages["_nominal"], "chemistry": "LCO", "cycles": rows.to_dict("records")}
    api = client.post("/predict", json=body).json()
    off = predict({k: packages[k] for k in ("soh", "rul")}, rows, packages["_nominal"], "LCO")
    for key in ("soh_pct", "rul_cycles"):
        assert api["results"][key]["value"] == pytest.approx(off["results"][key]["value"], rel=1e-9)
    csv = rows.to_csv(index=False).encode()
    r = client.post("/predict/csv", files={"file": ("x.csv", csv, "text/csv")}, data={"nominal_capacity_Ah": str(packages["_nominal"])})
    assert r.status_code == 200 and r.json()["results"]["soh_pct"]["value"] == pytest.approx(off["results"]["soh_pct"]["value"])
    bad = client.post("/predict", json={**body, "cycles": list(reversed(body["cycles"]))})
    assert bad.status_code == 422 and "kesin artan" in str(bad.json())
    assert client.post("/predict/csv", files={"file": ("x.csv", b"\x00\x01garbage", "text/csv")},
                       data={"nominal_capacity_Ah": "2"}).status_code == 422
    big = client.post("/predict/csv", files={"file": ("x.csv", b"a" * (2 * 1024 * 1024 + 10), "text/csv")},
                      data={"nominal_capacity_Ah": "2"})
    assert big.status_code == 413
