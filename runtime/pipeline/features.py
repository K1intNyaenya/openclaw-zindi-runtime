from __future__ import annotations

import pandas as pd



def normalize_features(train_df: pd.DataFrame, test_df: pd.DataFrame):
    train = train_df.copy()
    test = test_df.copy()

    for column in train.columns:
        train_series = train[column]
        test_series = test[column] if column in test.columns else None

        if _looks_like_datetime_column(column, train_series):
            train, test = _expand_datetime_column(train, test, column)
            continue

        if pd.api.types.is_bool_dtype(train_series):
            train[column] = train_series.fillna(False).astype(int)
            if test_series is not None:
                test[column] = test_series.fillna(False).astype(int)
            continue

        if pd.api.types.is_numeric_dtype(train_series):
            median = train_series.median()
            train[column] = train_series.fillna(median)
            if test_series is not None:
                test[column] = test_series.fillna(median)
            continue

        coerced_train = pd.to_numeric(train_series, errors="coerce")
        numeric_fraction = coerced_train.notna().mean()
        if numeric_fraction >= 0.9:
            median = coerced_train.median()
            train[column] = coerced_train.fillna(median)
            if test_series is not None:
                coerced_test = pd.to_numeric(test_series, errors="coerce")
                test[column] = coerced_test.fillna(median)
            continue

        train[column] = train_series.fillna("__missing__").astype(str)
        if test_series is not None:
            test[column] = test_series.fillna("__missing__").astype(str)

    return train, test



def _looks_like_datetime_column(column_name: str, series: pd.Series) -> bool:
    name = column_name.lower()
    if any(token in name for token in ["time", "date", "timestamp"]):
        return True
    sample = series.dropna().astype(str).head(20)
    if sample.empty:
        return False
    parsed = pd.to_datetime(sample, errors="coerce")
    return parsed.notna().mean() >= 0.8



def _expand_datetime_column(train: pd.DataFrame, test: pd.DataFrame, column: str):
    train_dt = pd.to_datetime(train[column], errors="coerce")
    test_dt = pd.to_datetime(test[column], errors="coerce") if column in test.columns else None

    features = {
        f"{column}__year": train_dt.dt.year,
        f"{column}__month": train_dt.dt.month,
        f"{column}__day": train_dt.dt.day,
        f"{column}__hour": train_dt.dt.hour,
        f"{column}__minute": train_dt.dt.minute,
        f"{column}__dayofweek": train_dt.dt.dayofweek,
    }
    for feature_name, values in features.items():
        median = values.median()
        train[feature_name] = values.fillna(median)
        if test_dt is not None:
            test_values = getattr(test_dt.dt, feature_name.split("__")[-1])
            test[feature_name] = test_values.fillna(median)

    train = train.drop(columns=[column])
    if column in test.columns:
        test = test.drop(columns=[column])
    return train, test
