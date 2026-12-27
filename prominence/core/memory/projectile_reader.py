# module: prominence.core.memory.projectile_reader
# RE source: runtime.dll, module init VA 0x181cf4ec0
# Confidence: [C] all names confirmed; fields [I]
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class _ProjectileCfg:  # line 17 [C]
    # Configuration for projectile reading [I]
    list_offset: int = 0   # [I]
    next_offset: int = 0   # [I]
    data_offset: int = 0   # [I]


def walks_list(reader: object, cfg: _ProjectileCfg, addr: int) -> list:  # line 31 [C]
    # Walk projectile linked list [I]
    return []


@dataclass
class Projectile:  # line 36 [C]
    # A projectile in memory [I]
    address: int = 0       # [I]
    speed: float = 0.0     # [I]
    turn_rate: float = 0.0  # [I]
