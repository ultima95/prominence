# module: prominence.core.memory.player_identity
# RE source: runtime.dll, module init VA 0x181cd6580
# Confidence: [C] all names/lines confirmed; bodies [I]
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class IdentityCfg:  # line 11 [C]
    # Configuration for player identity reading [I]
    name_offset: int = 0    # [I]
    name_len: int = 32      # [I]


@dataclass
class PlayerIdentity:  # line 18 [C]
    _known: bool = False      # [I]
    _key: str = ''            # [I]
    _label: str = ''          # [I]

    def known(self) -> bool:   # line 23 [C]
        return self._known

    def key(self) -> str:      # line 27 [C]
        return self._key

    def label(self) -> str:    # line 31 [C]
        return self._label

    def supports(self) -> bool:  # line 34 [C]
        return True  # [I]

    def read(self, reader: object, cfg: IdentityCfg) -> None:  # line 37 [C]
        # Reads player identity from memory using reader and cfg [I]
        pass  # [I]
