from __future__ import annotations

import json
from pathlib import Path
from typing import Dict



def write_run_summary(run_dir: str, payload: Dict) -> None:
    path = Path(run_dir)
    path.mkdir(parents=True, exist_ok=True)
    with open(path / "run_summary.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
