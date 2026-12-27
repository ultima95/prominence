# module: prominence.core.memory.mothership_reader
# RE source: runtime.dll, module init VA 0x181c94a40
# Confidence: [C] all names confirmed
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class _Cfg:  # line 15 [C]
    # Configuration for mothership reading [I]
    pass


def supports(profile_key: str) -> bool:  # line 21 [C]
    return True  # [I]


@dataclass
class Layout:  # line 33 [C]
    fields: list = field(default_factory=list)  # [I]

    @classmethod
    def from_fields(cls, fields: list) -> 'Layout':  # line 42 [C]
        return cls(fields=fields)  # [I]


@dataclass
class Mothership:  # line 50 [C]
    # Mothership state [I]
    nation: int = 0   # [I]
    hp: float = 0.0   # [I]


@dataclass
class WarPoint:  # line 57 [C]
    # Mothership war point [I]
    pos: tuple = (0.0, 0.0, 0.0)  # [I]


@dataclass
class MothershipWar:  # line 63 [C]
    # Mothership war state [I]
    points: list[WarPoint] = field(default_factory=list)  # [I]


def _manager(session: object) -> object | None:  # line 67 [C]
    # Get mothership manager from session [I]
    return getattr(getattr(session, 'memory', None), 'mothership_manager', None)  # [I]
