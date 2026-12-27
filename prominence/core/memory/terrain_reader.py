# module: prominence.core.memory.terrain_reader
# RE source: runtime.dll, module init VA 0x181e85e20
# Confidence: [C] all function names confirmed
from __future__ import annotations


def read_floor(session: object, x: float, z: float) -> float | None:  # line 9 [C]
    # Read terrain floor height at world position (x, z) [I]
    raise NotImplementedError  # [I]


def hud_height(session: object) -> float | None:  # line 23 [C]
    # HUD reference height [I]
    raise NotImplementedError  # [I]


def world_up(session: object) -> tuple[float, float, float] | None:  # line 26 [C]
    # World up vector [I]
    raise NotImplementedError  # [I]
