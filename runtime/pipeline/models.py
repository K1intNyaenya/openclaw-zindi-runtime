from __future__ import annotations

from catboost import CatBoostClassifier, CatBoostRegressor
from lightgbm import LGBMClassifier, LGBMRegressor
from xgboost import XGBClassifier, XGBRegressor



def create_model(task_type: str, model_name: str = "lightgbm", fast_mode: bool = False):
    catboost_iters = 120 if fast_mode else 400
    xgb_estimators = 120 if fast_mode else 400
    lgbm_estimators = 150 if fast_mode else 500

    if task_type == "regression":
        if model_name == "catboost":
            return CatBoostRegressor(verbose=50 if fast_mode else 0, random_state=42, iterations=catboost_iters)
        if model_name == "xgboost":
            return XGBRegressor(random_state=42, n_estimators=xgb_estimators)
        return LGBMRegressor(random_state=42, n_estimators=lgbm_estimators)

    if model_name == "catboost":
        return CatBoostClassifier(verbose=50 if fast_mode else 0, random_state=42, iterations=catboost_iters)
    if model_name == "xgboost":
        return XGBClassifier(random_state=42, n_estimators=xgb_estimators, eval_metric="logloss")
    return LGBMClassifier(random_state=42, n_estimators=lgbm_estimators)
