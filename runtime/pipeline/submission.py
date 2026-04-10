from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd



def validate_submission_file(submission_file: str, sample_submission_file: str) -> None:
    submission_path = Path(submission_file)
    sample_path = Path(sample_submission_file)

    if not submission_path.exists():
        raise FileNotFoundError(f"Submission file not found: {submission_file}")
    if not sample_path.exists():
        raise FileNotFoundError(f"Sample submission file not found: {sample_submission_file}")

    submission_df = pd.read_csv(submission_path)
    sample_df = pd.read_csv(sample_path)

    if list(submission_df.columns) != list(sample_df.columns):
        raise ValueError(
            f"Submission columns do not match sample submission. got={list(submission_df.columns)} expected={list(sample_df.columns)}"
        )

    if len(submission_df) != len(sample_df):
        raise ValueError(
            f"Submission row count does not match sample submission. got={len(submission_df)} expected={len(sample_df)}"
        )
