# module: prominence.core.memory.monster_info_reader
# RE source: runtime.dll, module init VA 0x181c8a400
# Confidence: [C] all names confirmed
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class MonsterInfo:  # line 15 [C]
    monster_id: int = 0   # [I]
    name: str = ''        # [I]
    kind: str = ''        # [I]


def supports(profile_key: str) -> bool:  # line 20 [C]
    return True  # [I]


def lookup(session: object, monster_id: int) -> Optional[MonsterInfo]:  # line 23 [C]
    ...  # [I]
