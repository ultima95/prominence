# module: prominence.core.process.session_constants
# RE source: runtime.dll, module init VA 0x182442050
# Confidence: [C] all constant names confirmed from string slots; values [I]
from __future__ import annotations

SHIP_LAYOUT_NOTICE_AFTER_S: float = 5.0        # [I]
STRUCT_SHIFT_CONFIRM_LOOKS: int = 3             # [I]
STRUCT_SHIFT_LOOK_GAP_S: float = 2.0            # [I]
STRUCT_SHIFT_MAX_WAIT_S: float = 30.0           # [I]
_SHUTTLE_RECHECK_LIMIT: int = 5                 # [I]
_SKILL_DISCOVERY_EVERY: int = 10                # [I]
_SKILL_DISCOVERY_FAST_TRIES: int = 3            # [I]
_OVERHEAT_FROM_SKILL_HOP: int = 2               # [I]
_UNKNOWN_SAFETY_CHECKS_BEFORE_DETACH: int = 3   # [I]

_AOB_OVERHEAT_DESC: str = 'Current Std. Weapon Overheat CD'  # [C]
