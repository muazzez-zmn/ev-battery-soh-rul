"""Model fabrikası.

Şimdilik yalnızca smoke testi için iki basit regresör vardır. RF/XGBoost (#13),
LSTM (#14) ve Transformer (#15) ilgili issue'larda buraya eklenecektir.
"""

from __future__ import annotations

from typing import Any, Callable

from sklearn.dummy import DummyRegressor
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


def _mean(params: dict[str, Any], seed: int) -> Pipeline:
    return make_pipeline(DummyRegressor(strategy="mean"))


def _ridge(params: dict[str, Any], seed: int) -> Pipeline:
    return make_pipeline(*make_preprocessor(), Ridge(alpha=params.get("alpha", 1.0)))


MODELS: dict[str, Callable[[dict[str, Any], int], Pipeline]] = {"mean": _mean, "ridge": _ridge}


def build_model(name: str, params: dict[str, Any] | None, seed: int) -> Pipeline:
    if name not in MODELS:
        raise KeyError(f"Bilinmeyen model {name!r}. Mevcut: {sorted(MODELS)}")
    return MODELS[name](params or {}, seed)
