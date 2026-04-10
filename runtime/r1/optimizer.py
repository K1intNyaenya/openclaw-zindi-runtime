from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class StrategyStep:
    name: str
    params: Dict[str, Any] = field(default_factory=dict)


class StrategyPlanner:
    """
    Lightweight strategy scaffold for future autonomous search.
    For now it emits a deterministic baseline plan instead of pretending to do RL.
    """

    def build_plan(self) -> List[StrategyStep]:
        return [
            StrategyStep(name="discover_data_schema"),
            StrategyStep(name="train_lightgbm_baseline"),
            StrategyStep(name="generate_submission"),
            StrategyStep(name="submit_if_valid"),
        ]
