# module: prominence.core.memory.quick_warp_button
# RE source: runtime.dll, module init VA 0x181df19d0
# Confidence: [C] function names confirmed; numeric constants [I]
# SOURCE_RECOVERY.md §5: quick_warp_button._BAKED confirmed as pattern
from __future__ import annotations

from typing import Optional

# [I] profile-keyed baked offsets; exact values not in evidence
_BAKED: dict[str, tuple] = {}  # [C name, I values]


def supports(profile_key: str) -> bool:  # line 6 [C]
    return profile_key in _BAKED


def read_rect(session: object) -> Optional[tuple]:  # line 9 [C]
    # Read quick warp button screen rect (x, y, w, h) from memory [I]
    return None
