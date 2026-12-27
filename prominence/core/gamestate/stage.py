# module: prominence.core.gamestate.stage
# RE source: runtime.dll, module init VA 0x181996310
# Confidence: [C] all class names, function names confirmed; field names [I]
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class BoxInfo:  # line 13 [C]
    x: float = 0.0   # [I]
    y: float = 0.0   # [I]
    w: float = 0.0   # [I]
    h: float = 0.0   # [I]


@dataclass
class StageInfo:  # line 22 [C]
    stage_id: int = 0           # [I]
    name: str = ''              # [I]
    localized: str = ''         # [I]
    is_base_map: bool = False   # [I]
    box: Optional[BoxInfo] = None  # [I]


_stages: dict[int, StageInfo] = {}  # [I] populated by _load()


def _load() -> dict[int, StageInfo]:  # line 32 [C]
    # [I] loads stage data from embedded resource; exact source unknown
    return {}


def lookup(stage_id: int) -> Optional[StageInfo]:  # line 49 [C]
    if not _stages:
        _stages.update(_load())
    return _stages.get(stage_id)


def localized_name(stage_id: int) -> str:  # line 52 [C]
    info = lookup(stage_id)
    return info.localized if info else str(stage_id)  # [I]


def is_base(stage_id: int) -> bool:  # line 57 [C]
    info = lookup(stage_id)
    return bool(info and info.is_base_map)


def all_stages() -> list[StageInfo]:  # line 69 [C]
    if not _stages:
        _stages.update(_load())
    return list(_stages.values())


def has_box(stage_id: int) -> bool:  # line 72 [C]
    info = lookup(stage_id)
    return info is not None and info.box is not None
