# module: prominence_shared.auth.field_bounds
# RE source: runtime.dll, module init VA 0x183ef6380, slot annotated 755 lines
# Confidence: [C] all function names, FieldBound field names, imports confirmed; bodies [I]
from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from typing import Any

from prominence_shared.auth.limits import FieldLimit, FIELD_LIMITS, GEARS, GAME_KEYS  # type: ignore[import]

_log = logging.getLogger(__name__)  # [C] 'log'


@dataclass
class FieldBound:  # line 11 [C]
    allowance: float   # [C] permitted bonus delta above baseline
    limits: FieldLimit # [C]
    codes: tuple       # [C] entitlement codes that granted this bound


def _bound(  # line 25 [C]
    field_key: str,
    game_key: str,
    gear: str,
    codes: tuple,
) -> FieldBound | None:
    # Looks up FieldLimit from FIELD_LIMITS, computes allowance. [I]
    for code, limit_list in FIELD_LIMITS.items():
        for lim in limit_list:
            if lim.field_key == field_key and code in codes:
                return FieldBound(allowance=lim.headroom, limits=lim, codes=codes)  # [I]
    return None


def parse_field_bounds(  # line 55 [C]
    session_data: dict,
    game_key: str,
) -> dict[str, FieldBound]:
    # Parses field bounds from server session response against FIELD_LIMITS. [I]
    result: dict[str, FieldBound] = {}
    codes = tuple(session_data.get('codes', []))  # [I]
    gear = session_data.get('gear', '')           # [I]
    for field_key in {lim.field_key for limits in FIELD_LIMITS.values() for lim in limits}:
        b = _bound(field_key, game_key, gear, codes)
        if b is not None:
            result[field_key] = b
    return result


def write_range(  # line 86 [C]
    bound: FieldBound,
    current: float,
) -> tuple[float, float]:
    # Returns (min, max) write range given the bound and current baseline value. [I]
    lo = current - bound.allowance  # [I]
    hi = current + bound.allowance  # [I]
    return lo, hi


def above_normal(  # line 105 [C]
    bound: FieldBound,
    value: float,
) -> bool:
    # True if value exceeds the normal (un-modified) baseline for this bound. [I]
    return value > bound.allowance  # [I]
