# module: prominence.core.memory.q_l
# RE source: runtime.dll, module init VA 0x181da2310
# Confidence: [C] all names; numeric values [I]
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

# Constants [C]
ENEMY       = 'ENEMY'       # [C]
MONSTER     = 'MONSTER'     # [C]
RADAR_KIND  = 'RADAR_KIND'  # [C]
_UNIT_KINDS: tuple = (ENEMY, MONSTER)  # [C]
_BASE_HI:  float = 1500.0   # [I]
_BONUS_HI: float = 300.0    # [I]
_CFG_BY_PROFILE: dict = {}  # [C] populated from GamePack


@dataclass
class TargetRangeCfg:  # line 14 [C]
    def_gun_lock: int  # [C]
    # other memory offsets [I]


@dataclass
class TargetRange:  # line 26 [C]
    _in_range: bool       = field(default=False, repr=False)  # [I]
    _supports: bool       = field(default=False, repr=False)  # [I]
    _target_ptr: int      = field(default=0,     repr=False)  # [I]

    def in_range(self) -> bool:        # line 31 [C]
        return self._in_range

    def supports(self) -> bool:        # line 34 [C]
        return self._supports

    def target_pointer(self) -> int:   # line 37 [C]
        return self._target_ptr


def _canonical(value: float) -> float:  # line 47 [C]
    ...  # [I]


def _f32(reader: object, addr: int) -> float:  # line 50 [C]
    return reader.read_f32(addr)  # [I]


def _triple(reader: object, addr: int) -> tuple:  # line 53 [C]
    ...  # [I] reads 3 consecutive f32s


def read(session: object, cfg: TargetRangeCfg) -> TargetRange:  # line 57 [C]
    ...  # [I]
