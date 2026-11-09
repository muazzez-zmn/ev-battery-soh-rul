from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.ensemble import RandomForestRegressor
from sklearn.dummy import DummyRegressor


def make_model(name, seed):
    if name == "mean":
        model = DummyRegressor(strategy="mean")
    elif name == "rf":
        model = RandomForestRegressor(n_estimators=150, max_depth=6, min_samples_leaf=5,
                                      random_state=seed, n_jobs=1)
    elif name == "xgb":
        from xgboost import XGBRegressor
        model = XGBRegressor(n_estimators=150, max_depth=3, learning_rate=0.04,
                             reg_lambda=5, random_state=seed, n_jobs=1)
    else:
        raise ValueError(f"Bilinmeyen model: {name}")
    return make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), model)
