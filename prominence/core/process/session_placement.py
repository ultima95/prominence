# module: prominence.core.process.session_placement
# RE source: runtime.dll, module init VA 0x182457bb0, constants base 0x1853bc1c0
# Confidence: [C] class name, all method names/lines, string constants confirmed by Nuitka slot decode
#             [I] method bodies, constant values
from __future__ import annotations

import logging
import time
from enum import Enum
from typing import Any

from prominence.core.process.session_constants import (  # [C] names; values from session_constants
    STRUCT_SHIFT_MAX_WAIT_S,
    STRUCT_SHIFT_LOOK_GAP_S,
    STRUCT_SHIFT_CONFIRM_LOOKS,
    SHIP_LAYOUT_NOTICE_AFTER_S,
)

_log = logging.getLogger(__name__)


class Severity(Enum):  # [C] confirmed from module slot
    # [I] exact members
    INFO = 'info'
    WARNING = 'warning'
    ERROR = 'error'


class SessionPlacementMixin:  # line 26 [C]

    # Module-level constants — imported from session_constants (single source of truth) [C names]
    STRUCT_SHIFT_MAX_WAIT_S = STRUCT_SHIFT_MAX_WAIT_S
    STRUCT_SHIFT_LOOK_GAP_S = STRUCT_SHIFT_LOOK_GAP_S
    STRUCT_SHIFT_CONFIRM_LOOKS = STRUCT_SHIFT_CONFIRM_LOOKS
    SHIP_LAYOUT_NOTICE_AFTER_S = SHIP_LAYOUT_NOTICE_AFTER_S

    def _clear_struct_shift(self) -> None:  # line 28 [C]
        # [I] resets struct-shift state
        pass

    def set_ship_placement_sender(self, sender: Any) -> None:  # line 44 [C]
        # [I]
        self._ship_placement_sender = sender  # type: ignore[attr-defined]

    def set_attach_placement_sender(self, sender: Any) -> None:  # line 47 [C]
        # [I]
        self._attach_placement_sender = sender  # type: ignore[attr-defined]

    def ship_layout_pending(self) -> bool:  # line 50 [C]
        # [I]
        return False

    def _note_layout_unverified(self) -> None:  # line 62 [C]
        # [I]
        pass

    def _publish_build_facts(self) -> None:  # line 69 [C]
        # [I] publishes build/struct-shift facts to session
        pass

    def _publish_client_version(self) -> None:  # line 75 [C]
        # [I] publishes expected client version; uses 'client_version' key [C]
        pass

    def _publish_write_freeze(self) -> None:  # line 94 [C]
        # [C] logs: '%s runs an anti-cheat: reads only, every change is off'
        # [C] calls q_b.set_frozen_purposes to freeze all write purposes
        # Fix: freeze _DEFAULT_ALLOWED (base set before subtraction), not listed_purposes()
        # listed_purposes() already subtracts frozen, so freezing its result clears on 2nd call
        from prominence.core.memory import q_b as write_policy
        client = getattr(self, '_client_key', None)  # [I]
        if not client:
            return
        ac_name = getattr(self, '_anticheat_name', client)  # [I]
        base = write_policy._DEFAULT_ALLOWED.get(client, frozenset())
        write_policy.set_frozen_purposes(client, base)
        _log.warning('%s runs an anti-cheat: reads only, every change is off', ac_name)  # [C]

    def _publish_block_health(self) -> None:  # line 105 [C]
        # [I] publishes block health state; uses 'attach_health' key [C]
        pass

    def _clear_health(self) -> None:  # line 120 [C]
        # [I]
        pass

    def _publish_attach_health(self) -> None:  # line 126 [C]
        # [I] publishes attach health; uses 'attach_health' string key [C]
        pass

    def struct_shift(self) -> Any:  # line 136 [C]
        # [I] returns current struct shift value; 'struct_shift' key [C]
        return getattr(self, '_struct_shift', None)  # [I]

    def _unplaced_wait_over(self) -> bool:  # line 139 [C]
        # [I]
        return False

    def _fill_in_struct_shift(self) -> None:  # line 153 [C]
        # [I] attempts to fill in struct shift from memory read
        pass

    def _say_features_paused(self) -> None:  # line 181 [C]
        # [I] emits instruction 'instruction.game_updated_adjusted' [C]
        pass

    def _say_readings_unavailable(self) -> None:  # line 185 [C]
        # [I]
        pass

    def _searching(self) -> None:  # line 188 [C]
        # [I] emits 'nothing' or searching state [C]
        pass

    def _searching_only_for_flight(self) -> None:  # line 191 [C]
        # [I]
        pass

    def _log_disagreements(self) -> None:  # line 197 [C]
        # [I] logs struct-shift disagreements with separator ', ' [C]
        pass

    def _stop_waiting_if_due(self) -> None:  # line 204 [C]
        # [I]
        pass

    def refresh_struct_shift(self) -> None:  # line 215 [C]
        # [I] triggers a struct-shift refresh look; 'refresh_struct_shift' key [C]
        pass

    def _place_struct_shift(self) -> None:  # line 221 [C]
        # [I] places/confirms struct shift result
        pass

    def _hold_on_contradiction(self) -> None:  # line 303 [C]
        # [I]
        pass

    def _report_struct_shift(self) -> None:  # line 313 [C]
        # [I] logs/reports final struct shift result
        pass
