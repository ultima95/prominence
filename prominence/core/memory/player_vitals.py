# module: prominence.core.memory.player_vitals
# RE source: runtime.dll, module init VA 0x181ce1400
# Confidence: [C] all class/function names, line numbers; bodies [I]
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class VitalField:  # line 18 [C]
    # Describes one vital stat field [I]
    key: str = ''          # [I]
    label: str = ''        # [I]
    unit: str = ''         # [I]
    offset: int = 0        # [I]


def fields_of(profile_key: str) -> list[VitalField]:  # line 24 [C]
    return []  # [I]


def fmt_value(field_obj: VitalField, value: float) -> str:  # line 33 [C]
    return f'{value:.1f}'  # [I]


def span(fields: list[VitalField]) -> int:  # line 40 [C]
    return len(fields)  # [I]


def instance(fields: list[VitalField], reader: object, base: int) -> 'PlayerVitals':  # line 46 [C]
    return PlayerVitals(fields=fields, values={})  # [I]


@dataclass
class PlayerVitals:  # line 56 [C]
    fields: list[VitalField] = field(default_factory=list)
    values: dict[str, float] = field(default_factory=dict)

    def __init__(self, fields: list[VitalField], values: dict):  # line 59 [C]
        self.fields = fields
        self.values = values

    def coalesced(self) -> dict[str, float]:  # line 71 [C]
        return self.values  # [I]

    def raw(self) -> dict[str, float]:  # line 74 [C]
        return self.values  # [I]

    def value(self, key: str) -> float | None:  # line 80 [C]
        return self.values.get(key)

    def all_values(self) -> dict[str, float]:  # line 87 [C]
        return self.values

    def block_entries(self) -> list:  # line 92 [C]
        return []  # [I]


@dataclass
class VitalBlock:  # line 95 [C]
    _fields: list[VitalField] = field(default_factory=list)
    _values: dict[str, float] = field(default_factory=dict)

    def __init__(self):  # line 98 [C]
        self._fields = []
        self._values = {}

    def coalesced(self) -> dict[str, float]:  # line 114 [C]
        return self._values  # [I]

    def value(self, key: str) -> float | None:  # line 117 [C]
        return self._values.get(key)
