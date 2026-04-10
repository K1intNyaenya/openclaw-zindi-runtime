from __future__ import annotations

from pathlib import Path
from typing import Dict

import yaml


BASE_DIR = Path(__file__).resolve().parent
CONFIG_DIR = BASE_DIR.parent / "config" / "competitions"


def load_template(template_name: str) -> Dict:
    template_path = BASE_DIR / f"{template_name}.yaml"
    if not template_path.exists():
        raise FileNotFoundError(f"Template not found: {template_path}")
    with open(template_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_competition_override(slug: str) -> Dict:
    override_path = CONFIG_DIR / f"{slug}.yaml"
    if not override_path.exists():
        return {}
    with open(override_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def merge_runtime_config(template_name: str, slug: str, inferred_profile: Dict) -> Dict:
    template = load_template(template_name)
    override = load_competition_override(slug)
    merged = dict(template)
    merged.update(inferred_profile)
    merged.update(override)
    return merged
