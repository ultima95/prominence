# module: prominence.core.memory.struct_shift
# RE source: runtime.dll, module init VA 0x181e6f4e0
# Confidence: [C] all class names, enum value names, method names confirmed; bodies [I]
from __future__ import annotations

from collections import Counter
from enum import Enum
from typing import Mapping, Optional

# Constants confirmed [C] by name; exact values [I]
MIN_AGREEING: int = 3        # [I]
MIN_RESOLVED: int = 2        # [I]
BASE_ENGINE_BLOCKS: int = 4  # [I]
NO_EVIDENCE_AT_BASE = 'NO_EVIDENCE_AT_BASE'  # [C]
FAIL = 'FAIL'                # [C]
PAGE: int = 4096             # [I] typical page size


class Status(Enum):  # line 13 [C]
    # Struct-shift detection status [C name]; values [I]
    UNKNOWN     = 'unknown'
    CONFIRMED   = 'confirmed'
    SUSPECT     = 'suspect'
    SHIFTED     = 'shifted'
    FAIL        = 'fail'


class Placement:  # line 23 [C]
    def __init__(self) -> None:  # [I]
        self._status: Status = Status.UNKNOWN
        self._base: Optional[int] = None
        self._waiting: bool = False
        self._votes: Counter = Counter()
        self._disagreements: dict[str, Status] = {}

    def conclusive(self) -> bool:    # line 31 [C]
        return self._status in (Status.CONFIRMED, Status.SHIFTED)  # [I]

    def ship_live(self) -> bool:     # line 35 [C]
        return self._base is not None and not self._waiting  # [I]

    def moved(self) -> bool:         # line 39 [C]
        return self._status == Status.SHIFTED  # [I]

    def unavailable(self) -> bool:   # line 43 [C]
        return self._base is None  # [I]

    def unproven(self) -> bool:      # line 47 [C]
        return self._status == Status.UNKNOWN  # [I]

    def suspect(self) -> bool:       # line 53 [C]
        return self._status == Status.SUSPECT  # [I]

    def shifted(self) -> bool:       # line 57 [C]
        return self._status == Status.SHIFTED  # [I]

    def patched(self) -> bool:       # line 61 [C]
        return False  # [I]

    def incomplete(self) -> bool:    # line 65 [C]
        return self.unproven()  # [I]

    def corroborated(self) -> bool:  # line 69 [C]
        return self._status == Status.CONFIRMED  # [I]

    def summary(self) -> str:        # line 73 [C]
        return self._status.value  # [I]

    def fill_in(self, base: int, status: Status = Status.CONFIRMED) -> None:  # line 78 [C]
        self._base = base
        self._status = status  # [I]

    def disagreements(self) -> Mapping[str, Status]:  # line 90 [C]
        return dict(self._disagreements)

    def read_object(self, reader: object, address: int) -> Optional[object]:  # line 98 [C]
        raise NotImplementedError  # [I]

    def set_active(self, base: int) -> None:  # line 115 [C]
        self._base = base
        self._waiting = False

    def active(self) -> Optional[int]:  # line 119 [C]
        return self._base if not self._waiting else None

    def set_waiting(self) -> None:   # line 122 [C]
        self._waiting = True

    def waiting(self) -> bool:       # line 126 [C]
        return self._waiting

    def clear(self) -> None:         # line 129 [C]
        self._base = None
        self._status = Status.UNKNOWN
        self._waiting = False
        self._votes.clear()
        self._disagreements.clear()

    def rebase(self, delta: int) -> None:  # line 133 [C]
        if self._base is not None:
            self._rebase_with(delta)

    def _rebase_with(self, delta: int) -> None:  # line 136 [C]
        if self._base is not None:
            self._base += delta  # [I]

    def frozen_purposes(self) -> frozenset:  # line 143 [C]
        # Returns q_b frozen purposes associated with this placement [I]
        return frozenset()  # [I]
