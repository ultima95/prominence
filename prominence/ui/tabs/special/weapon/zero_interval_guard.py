# module: prominence.ui.tabs.special.weapon.zero_interval_guard
# RE source: runtime.dll, module init VA 0x1836deff0
# Confidence: class name, all method names/lines [C]; bodies [I]
from __future__ import annotations

import logging
from typing import Any

_log = logging.getLogger(__name__)


class WeaponZeroIntervalGuardMixin:
    # State fields [I]
    _zero_tripped: bool  = False
    _zero_failing: bool  = False

    def interval_is_broken(self) -> bool:  # line 384 [C]
        # [I] checks reload channel for zero/broken interval
        return self._zero_tripped or self._zero_failing

    def _init_zero_guard(self) -> None:  # line 464 [C]
        self._zero_tripped = False
        self._zero_failing = False

    def _sync_zero_guard(self) -> None:  # line 474 [C]
        pass  # [I]

    def _rearm_zero_guard(self) -> None:  # line 484 [C]
        self._zero_tripped = False
        self._zero_failing = False

    def _poll_zero_interval(self) -> None:  # line 494 [C]
        # [C] reads reload channel, _zero_target, interval_is_broken; tracks _zero_tripped/_zero_failing
        target = self._zero_target()
        if target is None:
            return
        broken = self.interval_is_broken()
        if broken:
            self._zero_failing = True
        self._zero_tripped = broken

    def _zero_target(self) -> Any:  # line 504 [C]
        return None  # [I]

    def _reset_zero_interval(self) -> None:  # line 514 [C]
        # [C] resets zero interval via write_f64 (interval reset)
        ws = getattr(self, '_interval_write_service', None)  # [I]
        if ws is None:
            return
        offsets = getattr(self, '_offsets', {})
        target  = self._zero_target()
        if target is not None:
            ws.write_f64(offsets.get('reload_offset', 0), target)  # [C] write_f64 for interval
        self._rearm_zero_guard()
