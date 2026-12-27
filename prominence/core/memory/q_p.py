# module: prominence.core.memory.q_p
# RE source: runtime.dll, module init VA 0x181dbb310
# Confidence: [C] all class/function names, line numbers confirmed; bodies [I]
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class DamageViewCfg:  # line 16 [C]
    # Configuration for damage view reading [I]
    base_offset: int = 0    # [I]
    max_hits: int = 0       # [I]
    hit_size: int = 0       # [I]


@dataclass
class Hit:  # line 31 [C]
    # A single damage hit record [I]
    damage: int = 0         # [I]
    target_id: int = 0      # [I]
    source_id: int = 0      # [I]


def cfg(profile_key: str) -> DamageViewCfg | None:  # line 38 [C]
    return None  # [I]


def supports(profile_key: str) -> bool:  # line 41 [C]
    return cfg(profile_key) is not None  # [I]


def _layout(reader: object, cfg_obj: DamageViewCfg) -> int:  # line 44 [C]
    return 0  # [I]


def _hits(reader: object, layout: int, cfg_obj: DamageViewCfg) -> list[Hit]:  # line 48 [C]
    return []  # [I]


def decode(reader: object, cfg_obj: DamageViewCfg) -> list[Hit]:  # line 59 [C]
    layout = _layout(reader, cfg_obj)
    return _hits(reader, layout, cfg_obj)  # [I]


def read_hits(session: object) -> list[Hit]:  # line 63 [C]
    return []  # [I]


def read_identity(session: object) -> str | None:  # line 72 [C]
    return None  # [I]
