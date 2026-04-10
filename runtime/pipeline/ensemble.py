from __future__ import annotations

import numpy as np
import pandas as pd

from pipeline.features import normalize_features



def ensemble_predict(models, X_test: pd.DataFrame, task_type: str):
    _, X_clean = normalize_features(X_test.copy(), X_test.copy())

    if task_type == "regression":
        preds = [model.predict(X_clean) for model in models]
        return np.mean(preds, axis=0)

    if task_type == "binary":
        preds = []
        for model in models:
            proba = model.predict_proba(X_clean)
            preds.append(proba[:, 1] if proba.shape[1] > 1 else proba[:, 0])
        return np.mean(preds, axis=0)

    preds = [model.predict_proba(X_clean) for model in models]
    return np.mean(preds, axis=0)
