from __future__ import annotations

from typing import List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.model_selection import KFold, StratifiedKFold

from pipeline.evaluate import evaluate_predictions, choose_metric_name
from pipeline.features import normalize_features
from pipeline.models import create_model



def train_model(
    X: pd.DataFrame,
    y: pd.Series,
    task_type: str,
    metric_name: Optional[str] = None,
    categorical_features: Optional[List[str]] = None,
    model_name: str = "lightgbm",
    fast_mode: bool = True,
) -> Tuple[list, float, float]:
    metric = choose_metric_name(task_type=task_type, requested_metric=metric_name)

    X_clean, _ = normalize_features(X, X.copy())
    y_values = y.values
    X_values = X_clean

    configured_cats = set(categorical_features or [])
    inferred_cats = {
        column
        for column in X_values.columns
        if pd.api.types.is_object_dtype(X_values[column]) or pd.api.types.is_string_dtype(X_values[column])
    }
    categorical_features = sorted(configured_cats | inferred_cats)
    categorical_indices = [X_values.columns.get_loc(col) for col in categorical_features if col in X_values.columns]

    n_splits = 3 if fast_mode else 5
    splitter = (
        StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
        if task_type in {"binary", "multiclass"}
        else KFold(n_splits=n_splits, shuffle=True, random_state=42)
    )

    models = []
    fold_scores = []
    oof_predictions = None

    for fold_number, (train_idx, val_idx) in enumerate(splitter.split(X_values, y_values), start=1):
        X_train = X_values.iloc[train_idx]
        X_val = X_values.iloc[val_idx]
        y_train = y_values[train_idx]
        y_val = y_values[val_idx]

        print(f"Training fold {fold_number}/{n_splits} with model={model_name}")
        model = create_model(task_type=task_type, model_name=model_name, fast_mode=fast_mode)
        if model_name == "catboost":
            model.fit(X_train, y_train, cat_features=categorical_indices)
        else:
            model.fit(X_train, y_train)

        val_predictions = _predict_for_metric(model, X_val, task_type)
        fold_score = evaluate_predictions(y_val, val_predictions, task_type=task_type, metric_name=metric)
        print(f"Fold {fold_number} score ({metric}): {fold_score}")
        fold_scores.append(fold_score)
        models.append(model)

        if oof_predictions is None:
            if np.asarray(val_predictions).ndim == 1:
                oof_predictions = np.zeros(len(y_values))
            else:
                oof_predictions = np.zeros((len(y_values), np.asarray(val_predictions).shape[1]))
        oof_predictions[val_idx] = val_predictions

    overall_score = evaluate_predictions(y_values, oof_predictions, task_type=task_type, metric_name=metric)
    return models, float(np.mean(fold_scores)), float(overall_score)



def _predict_for_metric(model, X_val: pd.DataFrame, task_type: str):
    if task_type == "regression":
        return model.predict(X_val)
    if task_type == "binary":
        probabilities = model.predict_proba(X_val)
        return probabilities[:, 1] if probabilities.shape[1] > 1 else probabilities[:, 0]
    return model.predict_proba(X_val)
