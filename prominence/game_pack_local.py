from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any


def load_game_pack(path: Path) -> SimpleNamespace:
    """Load a parameter file and return as a SimpleNamespace (attribute access)."""
    data = json.loads(path.read_text(encoding='utf-8'))
    return _to_ns(data)


def _to_ns(obj: Any) -> Any:
    """Recursively convert dicts to SimpleNamespace for attribute access."""
    if isinstance(obj, dict):
        return SimpleNamespace(**{k: _to_ns(v) for k, v in obj.items()})
    if isinstance(obj, list):
        return [_to_ns(i) for i in obj]
    return obj


def available_packs(data_dir: Path) -> dict[str, Path]:
    """Return {stem: path} for each .json file in data_dir."""
    if not data_dir.exists():
        return {}
    return {p.stem: p for p in sorted(data_dir.glob('*.json'))}
