"""Model fabrikası: referans modeller (#12), Random Forest ve XGBoost (#13).

Her model, eğitimi ve tahmini aynı arayüzle yapan bir scikit-learn tahmincisidir:
``fit(X: DataFrame, y, sample_weight=None)`` ve ``predict(X: DataFrame)``. Geçersiz tahmin NaN döner;
örneğin eğimi pozitif hücrede eğim ekstrapolasyonu.

- **Ön işleme:** İmputer ve ölçekleyici pipeline içindedir; ``fit`` yalnız eğitim hücrelerinde çağrılır (#9).
  Çapraz veri seti senaryosunda hedef veri setinde hiçbir şey yeniden fit edilmez.
- **Arama uzayları:** ``SPECS[name].grid`` küçük ve sabittir; bütçe = ızgara boyutu.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import joblib
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler


def make_preprocessor(scale: bool = True) -> list:
    """Model pipeline'ının başına eklenen ön işleme adımları.

    Pipeline içinde oldukları için ``fit`` yalnız eğitim katlamasında çağrılır; doğrulama ve test
    yalnız ``transform`` görür (#9). Eksik değerler eğitim medyanıyla doldurulur ve
    ``add_indicator=True`` ile eksiklik maskesi ayrı girdi olarak korunur (#4).
    """
    steps: list = [SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True)]
    if scale:
        steps.append(StandardScaler())
    return steps


# --------------------------------------------------------------------------- referans modeller (#12)


class MeanLifeMinusAge(BaseEstimator, RegressorMixin):
    """RUL ≈ (eğitim hücrelerinin ortalama ömrü) − yaş. Ortalama hücre ağırlığıyla alınır."""

    def __init__(self, age_column: str = "age__cycles"):
        self.age_column = age_column

    def fit(self, X: pd.DataFrame, y, sample_weight=None):
        life = np.asarray(y, float) + X[self.age_column].to_numpy(float)
        w = np.ones_like(life) if sample_weight is None else np.asarray(sample_weight, float)
        self.mean_life_ = float(np.average(life, weights=w))
        return self

    def predict(self, X: pd.DataFrame):
        return np.maximum(self.mean_life_ - X[self.age_column].to_numpy(float), 0.0)


class SlopeExtrapolation(BaseEstimator, RegressorMixin):
    """RUL = (SOH_k − eşik) / (−eğim). Eğim, tahmin anına kadarki son 50 (yoksa 20) döngüden alınır.

    Eğim ≥ 0 veya tanımsızsa tahmin üretilmez (NaN) ve kapsama düşer. Eğitim verisi kullanılmaz.
    """

    def __init__(self, threshold_pct: float = 80.0, max_rul: float = 5000.0):
        self.threshold_pct = threshold_pct
        self.max_rul = max_rul

    def fit(self, X, y=None, sample_weight=None):
        self.fitted_ = True
        return self

    def predict(self, X: pd.DataFrame):
        soh = X["discharge_capacity_Ah__soh_mean10"].to_numpy(float)
        slope = X["discharge_capacity_Ah__slope50"].to_numpy(float)
        slope = np.where(np.isnan(slope), X["discharge_capacity_Ah__slope20"].to_numpy(float), slope) / 100.0
        with np.errstate(divide="ignore", invalid="ignore"):
            rul = (soh - self.threshold_pct) / (-slope)
        rul = np.where((slope < 0) & ~np.isnan(rul), np.clip(rul, 0, self.max_rul), np.nan)
        return rul


class PersistenceSOH(BaseEstimator, RegressorMixin):
    """Yalnız referans: bir önceki döngünün ölçülen SOH'u. T1 kuralı gereği ana tabloda yer almaz."""

    def fit(self, X, y=None, sample_weight=None):
        self.fitted_ = True
        return self

    def predict(self, X: pd.DataFrame):
        return X["discharge_capacity_Ah__soh_lag1"].to_numpy(float)


# --------------------------------------------------------------------------- model tanımları


def _xgb(params: dict[str, Any], seed: int):
    from xgboost import XGBRegressor

    return XGBRegressor(tree_method="hist", n_jobs=-1, random_state=seed, subsample=0.8, colsample_bytree=0.8,
                        **params)


def _seq(kind: str, defaults: dict[str, Any]):
    def build(params: dict[str, Any], seed: int):
        from src.models.sequence import SequenceRegressor

        return SequenceRegressor(kind=kind, seed=seed, **{**defaults, **params})

    return build


@dataclass(frozen=True)
class ModelSpec:
    build: Callable[[dict[str, Any], int], Any]
    tasks: tuple[str, ...]
    grid: list[dict[str, Any]] = field(default_factory=lambda: [{}])
    cell_weights: bool = True  # her hücre toplamda eşit ağırlık
    kind: str = "learned"  # learned | baseline | reference | sequence
    n_seeds: int = 1  # sıralı modeller tohuma duyarlı: 3 tohum (#14, #15)


SPECS: dict[str, ModelSpec] = {
    "train_mean": ModelSpec(lambda p, s: DummyRegressor(strategy="mean"), ("soh", "rul"), kind="baseline"),
    "mean_life_minus_age": ModelSpec(lambda p, s: MeanLifeMinusAge(), ("rul",), kind="baseline"),
    "slope_extrapolation": ModelSpec(lambda p, s: SlopeExtrapolation(**p), ("rul",), kind="baseline"),
    "soh_persistence_ref": ModelSpec(lambda p, s: PersistenceSOH(), ("soh",), kind="reference"),
    "ridge": ModelSpec(lambda p, s: make_pipeline(*make_preprocessor(), Ridge(alpha=p.get("alpha", 1.0))),
                       ("soh", "rul"), [{"alpha": a} for a in (0.1, 1.0, 10.0)], kind="baseline"),
    "random_forest": ModelSpec(
        lambda p, s: make_pipeline(*make_preprocessor(scale=False),
                                   RandomForestRegressor(n_estimators=300, n_jobs=-1, random_state=s, **p)),
        ("soh", "rul"),
        [{"max_depth": d, "min_samples_leaf": m, "max_features": f}
         for d in (None, 12) for m in (5, 20) for f in (1.0, 0.5)]),
    "xgboost": ModelSpec(
        _xgb, ("soh", "rul"),
        [{"max_depth": d, "learning_rate": lr, "n_estimators": 400, "reg_lambda": l}
         for d in (3, 6) for lr in (0.05, 0.1) for l in (1.0, 10.0)]),
    # Pencere uzunluğu kaynak doğrulamada seçilir (#14); boyutlar küçük tutulur (#15)
    "lstm": ModelSpec(_seq("lstm", {"hidden": 32, "layers": 1}), ("soh", "rul"),
                      [{"window": 10}, {"window": 30}], kind="sequence", n_seeds=3),
    "transformer": ModelSpec(_seq("transformer", {"hidden": 32, "layers": 2, "heads": 2}), ("soh", "rul"),
                             [{"window": 10}, {"window": 30}], kind="sequence", n_seeds=3),
}


def build_model(name: str, params: dict[str, Any] | None, seed: int):
    if name in ("mean",):  # smoke deneyi (configs/smoke.yaml) geriye uyumluluk
        return make_pipeline(DummyRegressor(strategy="mean"))
    if name not in SPECS:
        raise KeyError(f"Bilinmeyen model {name!r}. Mevcut: {sorted(SPECS)}")
    return SPECS[name].build(params or {}, seed)


def fit_model(model, X: pd.DataFrame, y, sample_weight=None):
    """Pipeline'larda ağırlığı son adıma iletir; ağırlık desteklemeyen tahminciler ağırlıksız eğitilir."""
    if sample_weight is None:
        return model.fit(X, y)
    if isinstance(model, Pipeline):
        return model.fit(X, y, **{f"{model.steps[-1][0]}__sample_weight": sample_weight})
    return model.fit(X, y, sample_weight=sample_weight)


def cell_weights(df: pd.DataFrame) -> np.ndarray:
    """Her hücreye toplam 1 ağırlık; ortalama ağırlık 1 olacak biçimde ölçeklenir."""
    n = df.groupby(["dataset_id", "cell_id"])["cell_id"].transform("size").to_numpy(float)
    w = 1.0 / n
    return w * len(w) / w.sum()


def save_model(path: str | Path, model, features: list[str], meta: dict[str, Any]) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "features": list(features), "meta": meta}, path)
    return path


def load_model(path: str | Path) -> dict[str, Any]:
    return joblib.load(path)
