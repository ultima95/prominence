# module: prominence.core.memory.q_g
# RE source: runtime.dll, module init VA 0x181d4f390
# Confidence: [C] class names, field names, constant names; bodies [I]
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

_SKYCLIENT  = '_SKYCLIENT'  # [C]
_MAX_DEPTH: int  = 8        # [I]
_NAME_BYTES: int = 64       # [I]
_CFG_BY_PROFILE: dict = {}  # [C] populated from GamePack at runtime


@dataclass
class EngineItemCfg:  # line 14 [C]
    boost_speed: int    # [C]
    boost_time_ms: int  # [C]

    def catalog_speeds(self) -> list:  # [C]
        ...  # [I]

    def cfg(self) -> object:  # [C]
        ...  # [I]

    def _catalog_speeds(self) -> list:  # [C] internal helper
        ...  # [I]

    def _find_slot(self, reader: object, addr: int) -> Optional[int]:  # [C]
        ...  # [I]


@dataclass
class EngineItem:  # line 44 [C]
    boost_speed: float    # [C]
    boost_time_ms: float  # [C]

    def boost_time_s(self) -> float:  # line 61 [C]
        return self.boost_time_ms / 1000.0  # [I] exact formula inferred from name
