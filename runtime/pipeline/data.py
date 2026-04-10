from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd


@dataclass
class CompetitionBundle:
    train_df: pd.DataFrame
    test_df: pd.DataFrame
    sample_submission_df: pd.DataFrame
    id_column: str
    target_column: str
    metric_name: Optional[str]
    task_type: str
    categorical_features: List[str]
    run_dir: Path
    train_path: Path
    test_path: Path
    sample_submission_path: Path
    submission_strategy: str = "default"

    @property
    def X_train(self):
        return self.train_df.drop(columns=[self.target_column])

    @property
    def y_train(self):
        return self.train_df[self.target_column]

    @property
    def X_test(self):
        return self.test_df.copy()

    def build_submission(self, predictions) -> Path:
        submission = self.sample_submission_df.copy()
        target_columns = [c for c in submission.columns if c != self.id_column]

        if self.submission_strategy == "duplicate_single_target_to_all_submission_columns":
            prediction_array = np.asarray(predictions).reshape(-1)
            for column in target_columns:
                submission[column] = prediction_array
        elif len(target_columns) == 1:
            target = target_columns[0]
            if hasattr(predictions, "ndim") and getattr(predictions, "ndim", 1) > 1:
                if predictions.shape[1] == 2:
                    submission[target] = predictions[:, 1]
                else:
                    submission[target] = predictions[:, 0]
            else:
                submission[target] = predictions
        else:
            prediction_array = np.asarray(predictions)
            if prediction_array.ndim == 1:
                for column in target_columns:
                    submission[column] = prediction_array
            elif prediction_array.ndim == 2 and prediction_array.shape[1] == len(target_columns):
                for idx, column in enumerate(target_columns):
                    submission[column] = prediction_array[:, idx]
            else:
                raise ValueError("Prediction shape does not match sample submission columns")

        output_path = self.run_dir / "submission.csv"
        submission.to_csv(output_path, index=False)
        return output_path


def prepare_competition_dataset(data_dir: str, run_dir: str, config: Optional[Dict] = None) -> CompetitionBundle:
    data_path = Path(data_dir)
    run_path = Path(run_dir)
    run_path.mkdir(parents=True, exist_ok=True)

    train_path = _find_csv(data_path, ["train"])
    test_path = _find_csv(data_path, ["test"])
    submission_path = _find_csv(data_path, ["sample", "submission"])

    config = config or {}

    train_df = pd.read_csv(train_path)
    test_df = pd.read_csv(test_path)
    sample_submission_df = pd.read_csv(submission_path)

    id_column = config.get("id_column") or _detect_id_column(train_df, test_df, sample_submission_df)
    target_column = config.get("target_column") or _detect_target_column(train_df, sample_submission_df, id_column)
    task_type = _detect_task_type(train_df[target_column])
    metric_name = None
    categorical_features = [
        column
        for column in train_df.drop(columns=[target_column]).columns
        if str(train_df[column].dtype) in {"object", "category", "bool"}
    ]

    test_df = _align_test_columns(train_df, test_df, target_column)

    submission_strategy = config.get("submission_strategy", "default")

    metadata = {
        "train_path": str(train_path),
        "test_path": str(test_path),
        "sample_submission_path": str(submission_path),
        "id_column": id_column,
        "target_column": target_column,
        "task_type": task_type,
        "categorical_features": categorical_features,
        "submission_strategy": submission_strategy,
    }
    with open(run_path / "dataset_metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    return CompetitionBundle(
        train_df=train_df,
        test_df=test_df,
        sample_submission_df=sample_submission_df,
        id_column=id_column,
        target_column=target_column,
        metric_name=metric_name,
        task_type=task_type,
        categorical_features=categorical_features,
        run_dir=run_path,
        train_path=train_path,
        test_path=test_path,
        sample_submission_path=submission_path,
        submission_strategy=submission_strategy,
    )


def load_dataset_metadata(run_dir: str) -> Dict:
    metadata_path = Path(run_dir) / "dataset_metadata.json"
    if not metadata_path.exists():
        return {}
    with open(metadata_path, "r", encoding="utf-8") as f:
        return json.load(f)


def _find_csv(root: Path, hints: List[str]) -> Path:
    csv_files = sorted(
        file_path
        for file_path in root.rglob("*.csv")
        if "__macosx" not in str(file_path).lower()
    )
    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in {root}")

    lower_hints = [hint.lower() for hint in hints]
    for file_path in csv_files:
        name = file_path.name.lower()
        if all(hint in name for hint in lower_hints):
            return file_path

    for file_path in csv_files:
        name = file_path.name.lower()
        if any(hint in name for hint in lower_hints):
            return file_path

    raise FileNotFoundError(f"Could not find CSV matching hints {hints} in {root}")


def _detect_id_column(train_df: pd.DataFrame, test_df: pd.DataFrame, sample_submission_df: pd.DataFrame) -> str:
    first_submission_col = sample_submission_df.columns[0]
    if first_submission_col in test_df.columns:
        return first_submission_col

    candidate_columns = [column for column in test_df.columns if column not in train_df.columns]
    if candidate_columns:
        return candidate_columns[0]

    return test_df.columns[0]


def _detect_target_column(train_df: pd.DataFrame, sample_submission_df: pd.DataFrame, id_column: str) -> str:
    submission_targets = [column for column in sample_submission_df.columns if column != id_column]
    shared = [column for column in submission_targets if column in train_df.columns]
    if len(shared) == 1:
        return shared[0]

    for fallback in ["target", "label", "y"]:
        if fallback in train_df.columns:
            return fallback

    if len(submission_targets) == 1:
        target = submission_targets[0]
        if target in train_df.columns:
            return target

    raise ValueError("Could not infer target column from train.csv and sample submission")


def _detect_task_type(target_series: pd.Series) -> str:
    if pd.api.types.is_float_dtype(target_series):
        unique_values = target_series.dropna().nunique()
        if unique_values > 20:
            return "regression"

    unique_values = target_series.dropna().nunique()
    return "binary" if unique_values <= 2 else "multiclass"


def _align_test_columns(train_df: pd.DataFrame, test_df: pd.DataFrame, target_column: str) -> pd.DataFrame:
    train_features = [column for column in train_df.columns if column != target_column]
    missing_columns = [column for column in train_features if column not in test_df.columns]
    for column in missing_columns:
        test_df[column] = np.nan
    return test_df[train_features]
