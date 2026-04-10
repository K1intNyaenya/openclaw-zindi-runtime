from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

import yaml


CONFIG_DIR = Path(__file__).resolve().parent / "competitions"


def build_competition_config_payload(inferred_profile: Dict, dataset_metadata: Optional[Dict] = None) -> Dict:
    dataset_metadata = dataset_metadata or {}
    payload = {
        "template_name": inferred_profile.get("template_name"),
        "task_type": inferred_profile.get("task_type"),
        "metric_name": inferred_profile.get("metric_name"),
        "model_name": inferred_profile.get("model_name"),
        "id_column": inferred_profile.get("id_column") or dataset_metadata.get("id_column"),
        "target_column": inferred_profile.get("target_column") or dataset_metadata.get("target_column"),
        "submission_limits": inferred_profile.get("submission_limits", []),
        "rule_hints": inferred_profile.get("rule_hints", []),
        "confidence_notes": inferred_profile.get("confidence_notes", []),
    }

    if dataset_metadata:
        payload["dataset_metadata"] = {
            "train_path": dataset_metadata.get("train_path"),
            "test_path": dataset_metadata.get("test_path"),
            "sample_submission_path": dataset_metadata.get("sample_submission_path"),
            "categorical_features": dataset_metadata.get("categorical_features", []),
        }

    return {k: v for k, v in payload.items() if v not in (None, [], {})}


def load_existing_competition_config(slug: str) -> Dict:
    path = CONFIG_DIR / f"{slug}.yaml"
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def merge_missing_fields(existing: Dict, inferred: Dict) -> Dict:
    merged = dict(existing)
    for key, value in inferred.items():
        if key not in merged:
            merged[key] = value
            continue

        current_value = merged.get(key)
        if isinstance(current_value, dict) and isinstance(value, dict):
            nested = dict(current_value)
            for nested_key, nested_value in value.items():
                if nested_key not in nested or nested[nested_key] in (None, [], ""):
                    nested[nested_key] = nested_value
            merged[key] = nested
        elif current_value in (None, [], ""):
            merged[key] = value
    return merged


def write_inferred_competition_config(
    slug: str,
    inferred_profile: Dict,
    dataset_metadata: Optional[Dict] = None,
    overwrite: bool = False,
) -> Path:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    path = CONFIG_DIR / f"{slug}.yaml"

    inferred_payload = build_competition_config_payload(inferred_profile, dataset_metadata=dataset_metadata)

    if path.exists() and not overwrite:
        existing = load_existing_competition_config(slug)
        payload = merge_missing_fields(existing, inferred_payload)
    else:
        payload = inferred_payload

    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(payload, f, sort_keys=False)
    return path
