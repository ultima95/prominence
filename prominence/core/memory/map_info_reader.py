# module: prominence.core.memory.map_info_reader
# RE source: runtime.dll, module init VA 0x181c5fab0
# Confidence: [C] all names confirmed; fields [I]
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class MapInfo:  # line 16 [C]
    map_id: int = 0        # [I]
    nation: int = 0        # [I]
    stage_id: int = 0      # [I]


def supports(profile_key: str) -> bool:  # line 21 [C]
    # [I]
    return True


def _decode(reader: object, cfg: object) -> MapInfo:  # line 24 [C]
    # [I]
    return MapInfo()


def read_all(session: object) -> Optional[MapInfo]:  # line 30 [C]
    # [I]
    return None
