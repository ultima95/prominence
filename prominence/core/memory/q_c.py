# module: prominence.core.memory.q_c
# RE source: runtime.dll, module init VA 0x181d17720
# Confidence: [C] all names, log message strings confirmed; bodies [I]
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional

_log = logging.getLogger(__name__)

# Base category constants [C names; member values I]
REQUIRED_BASES: frozenset = frozenset()    # [C]
RETRYABLE_BASES: frozenset = frozenset()   # [C]
STRUCTURAL_BASES: frozenset = frozenset()  # [C]
SYMBOL_BY_BASE: dict = {}                  # [C]

# Log message strings — all [C] from binary:
_MSG_INFO_GAME_MAIN_MISSED  = 'base_resolver: info_game_main AOB missed — using shuttle-{} fallback'
_MSG_MODULE_SCAN_MISSED     = 'base_resolver: module scan missed — swept {} executable region(s) process-wide'
_MSG_NO_EXEC_RANGES         = 'base_resolver: no executable ranges at module {} (falling back to a process-wide scan)'
_MSG_AOB_NOT_CLASS          = 'base_resolver: {base} AOB hit at {} is not its class — discarding'
_MSG_AOB_MISSED_GAME_OFFSET = 'base_resolver: {base} AOB missed — using game main+{} fallback'
_MSG_AOB_MISSED_GAME_CLASS  = 'base_resolver: {base} AOB missed — using game main{} (class checked)'
_MSG_BASE_OWN_CLASS         = 'base_resolver: {base} at {} (its own class, no pattern)'


@dataclass
class ResolvedBases:  # line 71 [C]
    _bases: dict = field(default_factory=dict)  # [I]

    def as_symbol_map(self) -> dict:  # [C]
        return dict(self._bases)  # [I]


def AG(*args) -> None: ...  # line 33 [C]; internal helper [I]
def AI(*args) -> None: ...  # line 38 [C]
def AJ(*args) -> None: ...  # line 44 [C]
def AK(*args) -> None: ...  # line 58 [C]

# Imports used [C]: _aob_native (native_twin), atum_database, aob
