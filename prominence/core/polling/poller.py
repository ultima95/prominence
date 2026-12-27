# module: prominence.core.polling.poller
# RE source: runtime.dll, module init VA 0x1823386f0
# Confidence: [C] all names, group constants, class/method names confirmed; bodies [I]
from __future__ import annotations

import logging
from typing import Callable, Optional

_log = logging.getLogger(__name__)

GROUP_FAST: str = 'fast'   # [I] value
GROUP_SLOW: str = 'slow'   # [I] value
GROUPS: tuple[str, ...] = (GROUP_FAST, GROUP_SLOW)  # [C]
ANTI_CAMP_ID: str = 'anti_camp'   # [C]
_MIN_INTERVAL_MS: int = 20        # [I]
_TICK_HIST: int = 100             # [I]
_DEFAULT_INTERVALS: dict[str, int] = {  # [I] values
    GROUP_FAST: 50,
    GROUP_SLOW: 500,
}


class MemoryPoller:  # line 27 [C]
    def __init__(self, session: object) -> None:  # line 34 [C]
        self._session = session  # [I]
        self._intervals: dict[str, int] = dict(_DEFAULT_INTERVALS)
        self._subscribers: dict[str, list[Callable]] = {g: [] for g in GROUPS}

    def subscribe(self, cb: Callable, group: str = GROUP_SLOW) -> None:  # line 50 [C]
        self._subscribers.setdefault(group, []).append(cb)  # [I]

    def unsubscribe(self, cb: Callable) -> None:  # line 53 [C]
        for subs in self._subscribers.values():
            if cb in subs:
                subs.remove(cb)  # [I]

    def set_interval(self, group: str, ms: int) -> None:  # line 56 [C]
        self._intervals[group] = max(ms, _MIN_INTERVAL_MS)  # [I]

    def interval_ms(self, group: str) -> int:  # line 61 [C]
        return self._intervals.get(group, _DEFAULT_INTERVALS.get(group, _MIN_INTERVAL_MS))  # [I]
