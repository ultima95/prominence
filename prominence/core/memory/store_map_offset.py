# module: prominence.core.memory.store_map_offset
# RE source: runtime.dll, module init VA 0x181e54090
# Confidence: [C] function names confirmed; internals [I]
from __future__ import annotations

from typing import Optional

_stored_offset: Optional[int] = None  # [I]
_stored_answer: object = None          # [I]
_answer_map: dict[str, int] = {}       # [I]


def set_answer(offset: int, answer: object) -> None:  # line 6 [C]
    global _stored_offset, _stored_answer
    _stored_offset = offset
    _stored_answer = answer  # [I]


def clear() -> None:  # line 15 [C]
    global _stored_offset, _stored_answer
    _stored_offset = None
    _stored_answer = None
    _answer_map.clear()  # [I]


def map_offset(key: str) -> Optional[int]:  # line 19 [C]
    return _answer_map.get(key)  # [I]
