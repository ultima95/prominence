# module: prominence.ui.tabs.special.weapon.blast_row
# RE source: runtime.dll, module init VA 0x183605a30
# Confidence: class name, all method names [C]; bodies [I]; no direct write_* [C]
from __future__ import annotations

from typing import Any, Optional


class BlastRow:
    # UI model for missile blast row; write plan consumed by shots_guard/feature path [C]

    def __init__(self) -> None:  # [I]
        self._state: Any        = None
        self._planned: float    = 0.0
        self._removal: float    = 0.0
        self._applied: bool     = False
        self._removed: bool     = False
        self._holds_write: bool = False

    def set_state(self, state: Any) -> None:  # [C]
        self._state = state

    def planned_value(self) -> float:  # [C]
        return self._planned

    def removal_value(self) -> float:  # [C]
        return self._removal

    def note_applied(self) -> None:  # [C]
        self._applied = True
        self._holds_write = True

    def note_removed(self) -> None:  # [C]
        self._removed = True
        self._holds_write = False

    def holds_a_write(self) -> bool:  # [C]
        return self._holds_write

    def commit_inputs(self) -> None:  # [C]
        pass  # [I]

    def clear_inputs(self) -> None:  # [C]
        self._planned = 0.0

    def inputs_signature(self) -> Any:  # [C]
        return self._planned  # [I]

    def applies(self) -> bool:  # [C]
        return self._planned > 0.0  # [I]

    def box(self) -> Any:  # [C]
        return None  # [I] UI widget reference

    def ours_m(self) -> float:  # [C]
        return self._planned  # [I]

    def _apply_ceiling(self) -> None:  # [C]
        pass  # [I]

    def _refresh_info(self) -> None:  # [C]
        pass  # [I]

    def _enchanted(self) -> bool:  # [C]
        return False  # [I]

    def _editable(self) -> bool:  # [C]
        return True  # [I]
