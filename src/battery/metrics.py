import numpy as np
import pandas as pd


def score_predictions(predictions: pd.DataFrame):
    if predictions.empty:
        raise ValueError("Değerlendirilecek tahmin yok")
    if not np.isfinite(predictions[["truth", "prediction"]]).all().all():
        raise ValueError("Tahminler ve etiketler sonlu olmalı")
    cells = []
    for group, part in predictions.groupby(["dataset_id", "cell_id"]):
        e = part.prediction.to_numpy() - part.truth.to_numpy()
        cells.append({"dataset_id": group[0], "cell_id": group[1], "n": len(e),
                      "mae": float(np.abs(e).mean()), "rmse": float(np.sqrt((e**2).mean())),
                      "bias": float(e.mean())})
    table = pd.DataFrame(cells)
    errors = predictions.prediction - predictions.truth
    return {"macro_mae": float(table.mae.mean()), "macro_rmse": float(table.rmse.mean()),
            "macro_bias": float(table.bias.mean()), "micro_mae": float(errors.abs().mean()),
            "n_cells": len(table), "n_predictions": len(predictions)}, table
