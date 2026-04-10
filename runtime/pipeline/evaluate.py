from __future__ import annotations

from typing import Optional

import numpy as np
from sklearn.metrics import accuracy_score, log_loss, mean_absolute_error, mean_squared_error, roc_auc_score



def choose_metric_name(task_type: str, requested_metric: Optional[str] = None) -> str:
    if requested_metric:
        return requested_metric
    if task_type == "regression":
        return "rmse"
    if task_type == "binary":
        return "roc_auc"
    return "log_loss"



def evaluate_predictions(y_true, y_pred, task_type: str, metric_name: str) -> float:
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    metric_name = metric_name.lower()

    if metric_name == "roc_auc":
        return float(roc_auc_score(y_true, y_pred))
    if metric_name == "accuracy":
        if y_pred.ndim > 1:
            y_pred = y_pred.argmax(axis=1)
        else:
            y_pred = (y_pred >= 0.5).astype(int)
        return float(accuracy_score(y_true, y_pred))
    if metric_name == "log_loss":
        return float(log_loss(y_true, y_pred))
    if metric_name == "mae":
        return float(mean_absolute_error(y_true, y_pred))
    if metric_name == "rmse":
        return float(np.sqrt(mean_squared_error(y_true, y_pred)))

    raise ValueError(f"Unsupported metric: {metric_name}")
