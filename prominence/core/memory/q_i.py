# module: prominence.core.memory.q_i
# RE source: runtime.dll, module init VA 0x181d89e40
# Confidence: [C] all names confirmed from string slots; bodies [I]
from __future__ import annotations

import itertools
import logging
import threading
from dataclasses import dataclass
from typing import Optional

_log = logging.getLogger(__name__)
_lock = threading.Lock()  # [C]

PURPOSE_BLOCKS: dict[str, list['Block']] = {}  # [C]
_BLOCKS: list['Block'] = []                    # [C]


@dataclass
class Block:  # line 11 [C]
    start: int   # [I] field name inferred
    length: int  # [C]

    def end(self) -> int:  # line 17 [C]
        return self.start + self.length  # [I]

    def contains(self, addr: int) -> bool:  # line 20 [C]
        return self.start <= addr < self.end()  # [I]


def install(blocks: list[Block]) -> None:  # line 25 [C]
    global _BLOCKS
    with _lock:
        _BLOCKS = list(blocks)  # [I]


def _unusable(addr: int, size: int) -> bool:  # line 37 [C]
    end = addr + size
    for b in _BLOCKS:
        if addr < b.end() and end > b.start:
            return True  # [I]
    return False


def clear() -> None:  # line 51 [C]
    global _BLOCKS
    with _lock:
        _BLOCKS = []  # [I]


def blocks_for(purpose: str) -> list[Block]:  # line 56 [C]
    return PURPOSE_BLOCKS.get(purpose, [])  # [I]


def block_of(addr: int) -> Optional[Block]:  # line 60 [C]
    for b in _BLOCKS:
        if b.contains(addr):
            return b  # [I]
    return None


def purposes_touching(addr: int, size: int) -> frozenset[str]:  # line 65 [C]
    end = addr + size
    result: set[str] = set()
    for purpose, blocks in PURPOSE_BLOCKS.items():
        for b in blocks:
            if addr < b.end() and end > b.start:
                result.add(purpose)
    return frozenset(result)  # [I]
