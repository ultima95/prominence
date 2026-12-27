# module: prominence.core.memory.player_effects
# RE source: runtime.dll, module init VA 0x181cd3c80
# Confidence: [C] all function names confirmed
from __future__ import annotations


def read_active_effect_ids(session: object) -> list[int]:  # line 12 [C]
    # Read active effect IDs from memory [I]
    ...


def read_active_effect_list(session: object) -> list:  # line 16 [C]
    # Read full active effect list [I]
    ...


def has_effect(session: object, effect_id: int) -> bool:  # line 25 [C]
    # Check if a specific effect is active [I]
    ids = read_active_effect_ids(session)  # [I]
    return effect_id in ids if ids else False
