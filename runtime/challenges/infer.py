from __future__ import annotations

from typing import Dict, Optional


DEFAULT_TEMPLATE_BY_TASK = {
    "binary": "tabular_binary",
    "multiclass": "tabular_multiclass",
    "regression": "tabular_regression",
    "time_series": "time_series_basic",
    "nlp": "text_classification",
    "vision": "vision_classification",
}


def infer_competition_profile(challenge_summary: Dict, dataset_metadata: Optional[Dict] = None) -> Dict:
    dataset_metadata = dataset_metadata or {}

    task_type = _choose_task_type(challenge_summary, dataset_metadata)
    metric_name = _choose_metric(challenge_summary, dataset_metadata, task_type)
    template_name = DEFAULT_TEMPLATE_BY_TASK.get(task_type, "tabular_binary")

    profile = {
        "task_type": task_type,
        "metric_name": metric_name,
        "template_name": template_name,
        "id_column": dataset_metadata.get("id_column"),
        "target_column": dataset_metadata.get("target_column"),
        "submission_limits": challenge_summary.get("submission_limit_hints", []),
        "rule_hints": challenge_summary.get("rule_hints", []),
        "confidence_notes": _build_confidence_notes(challenge_summary, dataset_metadata, task_type, metric_name),
    }
    return profile


def _choose_task_type(challenge_summary: Dict, dataset_metadata: Dict) -> str:
    candidates = challenge_summary.get("task_candidates") or []
    data_hints = set(challenge_summary.get("data_hints") or [])
    if candidates:
        for candidate in ["vision", "nlp", "time_series", "regression", "multiclass", "binary"]:
            if candidate in candidates:
                return candidate
    if "image" in data_hints:
        return "vision"
    if "text" in data_hints:
        return "nlp"
    if dataset_metadata.get("task_type"):
        return dataset_metadata["task_type"]
    return "binary"


def _choose_metric(challenge_summary: Dict, dataset_metadata: Dict, task_type: str) -> str:
    metric_candidates = challenge_summary.get("metric_candidates") or []
    if metric_candidates:
        priority = ["roc_auc", "log_loss", "rmse", "mae", "accuracy", "f1", "mape"]
        for metric in priority:
            if metric in metric_candidates:
                return metric
        return metric_candidates[0]
    if dataset_metadata.get("metric_name"):
        return dataset_metadata["metric_name"]
    if task_type in {"regression", "time_series"}:
        return "rmse"
    if task_type == "multiclass":
        return "log_loss"
    if task_type == "vision":
        return "accuracy"
    return "roc_auc"


def _build_confidence_notes(challenge_summary: Dict, dataset_metadata: Dict, task_type: str, metric_name: str):
    notes = []
    if challenge_summary.get("task_candidates"):
        notes.append(f"task inferred from page hints: {challenge_summary['task_candidates']}")
    if challenge_summary.get("metric_candidates"):
        notes.append(f"metric inferred from page hints: {challenge_summary['metric_candidates']}")
    if challenge_summary.get("submission_limit_hints"):
        notes.append(f"submission limits hinted on page: {challenge_summary['submission_limit_hints']}")
    if dataset_metadata.get("target_column"):
        notes.append(f"target inferred from dataset/sample submission: {dataset_metadata['target_column']}")
    notes.append(f"selected task_type={task_type}, metric={metric_name}")
    return notes
