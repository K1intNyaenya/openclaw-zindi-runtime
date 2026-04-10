from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List

from bs4 import BeautifulSoup


METRIC_PATTERNS = {
    "roc_auc": [r"\broc\s*-?\s*auc\b", r"area under (the )?roc", r"auc score"],
    "log_loss": [r"\blog\s*loss\b", r"cross[- ]entropy", r"multi-class logarithmic loss"],
    "accuracy": [r"\baccuracy\b"],
    "f1": [r"\bf1\b", r"f1-score", r"f1 score"],
    "rmse": [r"\brmse\b", r"root mean squared error"],
    "mae": [r"\bmae\b", r"mean absolute error"],
    "mape": [r"\bmape\b", r"mean absolute percentage error"],
}

TASK_PATTERNS = {
    "binary": [r"binary classification", r"two classes", r"0/1 target"],
    "multiclass": [r"multiclass", r"multi-class", r"multiple classes"],
    "regression": [r"regression", r"continuous target", r"predict .* value"],
    "time_series": [r"time series", r"forecast", r"chronological", r"future values"],
    "nlp": [r"text classification", r"natural language", r"nlp", r"sentiment", r"document"],
    "vision": [r"image classification", r"computer vision", r"images?", r"object detection"],
}


def summarize_competition_html(html: str, competition_slug: str, run_dir: str | None = None) -> Dict:
    soup = BeautifulSoup(html, "html.parser")
    title = _extract_title(soup)
    text = _normalize_text(soup.get_text(" ", strip=True))
    links = _extract_links(soup)

    summary = {
        "slug": competition_slug,
        "title": title,
        "metric_candidates": _find_metric_candidates(text),
        "task_candidates": _find_task_candidates(text),
        "submission_hints": _extract_submission_hints(text),
        "data_hints": _extract_data_hints(text),
        "rule_hints": _extract_rule_hints(text),
        "submission_limit_hints": _extract_submission_limits(text),
        "important_links": links[:25],
        "raw_excerpt": text[:4000],
    }

    if run_dir:
        run_path = Path(run_dir)
        run_path.mkdir(parents=True, exist_ok=True)
        with open(run_path / "challenge_summary.json", "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)

    return summary


def _extract_title(soup: BeautifulSoup) -> str:
    if soup.title and soup.title.string:
        return soup.title.string.strip()
    header = soup.find(["h1", "h2"])
    return header.get_text(" ", strip=True) if header else "Untitled competition"


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _find_metric_candidates(text: str) -> List[str]:
    matches = []
    lowered = text.lower()
    for metric, patterns in METRIC_PATTERNS.items():
        if any(re.search(pattern, lowered) for pattern in patterns):
            matches.append(metric)
    return matches


def _find_task_candidates(text: str) -> List[str]:
    matches = []
    lowered = text.lower()
    for task, patterns in TASK_PATTERNS.items():
        if any(re.search(pattern, lowered) for pattern in patterns):
            matches.append(task)
    return matches


def _extract_submission_hints(text: str) -> List[str]:
    hints = []
    lowered = text.lower()
    for phrase in [
        "sample submission",
        "submit a csv",
        "submission file",
        "columns",
        "leaderboard",
        "daily submissions",
    ]:
        if phrase in lowered:
            hints.append(phrase)
    return hints


def _extract_rule_hints(text: str) -> List[str]:
    hints = []
    lowered = text.lower()
    for phrase in [
        "evaluation metric",
        "submission format",
        "rules",
        "leaderboard",
        "private leaderboard",
        "public leaderboard",
        "eligibility",
        "deadline",
    ]:
        if phrase in lowered:
            hints.append(phrase)
    return hints


def _extract_submission_limits(text: str) -> List[str]:
    hints = []
    lowered = text.lower()
    patterns = [
        r"\b\d+\s+submissions? per day\b",
        r"\bmaximum of \d+ submissions?\b",
        r"\bup to \d+ submissions?\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, lowered)
        if match:
            hints.append(match.group(0))
    return hints


def _extract_data_hints(text: str) -> List[str]:
    hints = []
    lowered = text.lower()
    for phrase in ["train.csv", "test.csv", "sample_submission", "image", "text", "tabular"]:
        if phrase in lowered:
            hints.append(phrase)
    return hints


def _extract_links(soup: BeautifulSoup) -> List[Dict[str, str]]:
    links = []
    for link in soup.select("a[href]"):
        href = link.get("href", "").strip()
        text = link.get_text(" ", strip=True)
        if href:
            links.append({"text": text[:200], "href": href})
    return links
