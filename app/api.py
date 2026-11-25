"""FastAPI tahmin servisi (#19).

Çalıştırma::

    pip install -r requirements-api.txt
    python -m src.serve.package --features reports/real/features --out models/package
    MODEL_DIR=models/package uvicorn app.api:app --port 8000

Uçlar:

- ``GET /health``: servis ve paket durumu.
- ``GET /models``: yüklü paketlerin sürümü, görevi, öznitelikleri, eğitim alanı ve gerekli geçmiş.
- ``POST /predict``: JSON ``{"nominal_capacity_Ah": 2.0, "chemistry": "LCO", "cycles": [{...}, ...]}``.
- ``POST /predict/csv``: CSV dosyası (en çok 2 MB) ve ``nominal_capacity_Ah`` form alanı.

**Güvenlik:**

- Modeller yalnız sunucudaki ``MODEL_DIR`` klasöründen yüklenir; istemciden model veya pickle kabul edilmez.
- Yüklenen CSV yalnız bellekte işlenir; diske yazılmaz, işlem bitince bellekten atılır.
"""

from __future__ import annotations

import io
import os
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from src.serve.package import load_package
from src.serve.predictor import MAX_ROWS, InputError, predict

MAX_CSV_BYTES = 2 * 1024 * 1024
MODEL_DIR = Path(os.environ.get("MODEL_DIR", "models/package"))


def load_packages(model_dir: Path = MODEL_DIR) -> dict[str, dict]:
    pkgs = {}
    for task in ("soh", "rul"):
        p = model_dir / f"{task}.joblib"
        if p.is_file():
            pkgs[task] = load_package(p)
    return pkgs


class Cycle(BaseModel):
    cycle_index: int
    charge_time_s: float | None = None
    discharge_capacity_Ah: float | None = None
    temperature_mean_C: float | None = None
    temperature_max_C: float | None = None


class PredictRequest(BaseModel):
    nominal_capacity_Ah: float = Field(..., gt=0)
    chemistry: str | None = None
    all_cycles: bool = False
    cycles: list[Cycle] = Field(..., min_length=1, max_length=MAX_ROWS)


def create_app(model_dir: Path | None = None) -> FastAPI:
    app = FastAPI(title="Batarya SOH/RUL tahmin servisi", version="1.0")
    app.state.packages = load_packages(model_dir or MODEL_DIR)

    def _run(df: pd.DataFrame, nominal: float, chemistry: str | None, all_cycles: bool) -> dict[str, Any]:
        if not app.state.packages:
            raise HTTPException(503, "yüklü model paketi yok (MODEL_DIR)")
        try:
            return predict(app.state.packages, df, nominal, chemistry, all_cycles)
        except InputError as e:
            raise HTTPException(422, {"errors": e.errors}) from None

    @app.get("/health")
    def health():
        return {"status": "ok" if app.state.packages else "no_models", "tasks": sorted(app.state.packages)}

    @app.get("/models")
    def models():
        return {t: {k: p["meta"][k] for k in ("version", "task", "model", "feature_set", "features", "unit",
                                               "target_config", "min_history_cycles", "training_domain",
                                               "internal_validation", "created_utc")}
                for t, p in app.state.packages.items()}

    @app.post("/predict")
    def predict_json(req: PredictRequest):
        df = pd.DataFrame([c.model_dump() for c in req.cycles]).dropna(axis=1, how="all")
        return _run(df, req.nominal_capacity_Ah, req.chemistry, req.all_cycles)

    @app.post("/predict/csv")
    async def predict_csv(file: UploadFile = File(...), nominal_capacity_Ah: float = Form(...),
                          chemistry: str | None = Form(None)):
        raw = await file.read(MAX_CSV_BYTES + 1)
        if len(raw) > MAX_CSV_BYTES:
            raise HTTPException(413, f"dosya en çok {MAX_CSV_BYTES // 1024} KB olabilir")
        try:
            df = pd.read_csv(io.BytesIO(raw))
        except Exception:
            raise HTTPException(422, {"errors": ["CSV okunamadı (virgülle ayrılmış, başlık satırlı olmalı)"]}) from None
        finally:
            del raw
        return _run(df, nominal_capacity_Ah, chemistry, False)

    return app


app = create_app()
