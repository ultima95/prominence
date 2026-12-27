# module: prominence.core.process.base_retry
# RE source: runtime.dll, module init VA 0x1823684f0, constants base 0x1853b55a0
# Confidence: [C] class name, all method names/lines confirmed; [I] field values, body logic
from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class RetryResult:  # line 20 [C]
    # [I] fields — small dataclass tracking retry timing state
    due: bool = False
    count: int = 0
    _next_at: float = field(default=0.0, repr=False)  # [I]
    _backoff_s: float = field(default=1.0, repr=False)  # [I]

    def __init__(self) -> None:  # line 27 [C]
        self.due = False
        self.count = 0
        self._next_at = 0.0
        self._backoff_s = 1.0

    def reset(self) -> None:  # line 30 [C]
        # [I] resets retry state; clears due flag and backoff
        self.due = False
        self.count = 0
        self._next_at = 0.0
        self._backoff_s = 1.0

    def _due(self) -> bool:  # line 39 [C]
        # [I] checks whether a retry is due based on monotonic clock
        return time.monotonic() >= self._next_at

    def look(self) -> bool:  # line 67 [C]
        # [I] performs one look: returns True if due, advances backoff
        if self._due():
            self.due = True
            self.count += 1
            self._backoff_s = min(self._backoff_s * 2, 60.0)  # [I]
            self._next_at = time.monotonic() + self._backoff_s
            return True
        return False
