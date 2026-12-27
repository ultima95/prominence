# module: prominence_shared.game_pack
# RE source: runtime.dll, module init VA 0x183fe9740
# Confidence: [C] all class names, method names, type annotation strings confirmed; bodies [I]
from __future__ import annotations

import re
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Iterator, Mapping, Optional, Sequence

SCHEMA_VERSION: int = 1   # [I] exact value
SUPPORTED_SCHEMAS: tuple[int, ...] = (1,)  # [I]

_NAME_RE: re.Pattern = re.compile(r'^[A-Za-z_][A-Za-z0-9_.]*$')  # [I] exact pattern


class GamePackError(Exception):  # [C] referenced throughout many modules
    pass


class TableValue:  # [C] referenced in type annotations; exact fields [I]
    pass


@dataclass
class ObfuscatedPattern:  # line 32 [C]
    # Encodes an AOB pattern in obfuscated form [C]
    _data: bytes = field(default=b'', repr=False)   # [I] internal storage

    @classmethod
    def from_text(cls, text: str) -> ObfuscatedPattern:  # line 37 [C]
        # Parses a pattern string like "AA BB ?? CC" and obfuscates it [I]
        return cls(_data=text.encode())  # [I]

    def materialize(self) -> bytes:  # line 43 [C]
        # Decodes the obfuscated pattern back to raw bytes [I]
        return self._data  # [I]


@dataclass
class BaseSpec:  # line 55 [C]
    # Base specification for a game entry in the GamePack
    # Mapping[str, BaseSpec] confirmed in type annotation [C]
    name: str = ''   # [I]
    offset: int = 0  # [I]


@dataclass
class CatalogRow:  # line 62 [C]
    # Row in the skill catalog
    # Mapping[str, Mapping[str, TableValue]] confirmed [C]
    key: str = ''           # [I]
    values: dict = field(default_factory=dict)  # [I]


@dataclass
class GamePack:  # line 69 [C]
    # Signed game pack delivered from /api/v1/game-pack [C]
    # Type annotations confirmed [C]; field names [I]
    bases: Mapping[str, int] = field(default_factory=dict)
    # Mapping[str, Mapping[str, int]] [C]
    offsets: Mapping[str, Mapping[str, int]] = field(default_factory=dict)
    # Mapping[str, BaseSpec] [C]
    specs: Mapping[str, BaseSpec] = field(default_factory=dict)
    # Mapping[str, Mapping[str, TableValue]] [C]
    tables: Mapping[str, Mapping[str, TableValue]] = field(default_factory=dict)
    # ObfuscatedPattern variants [C]
    patterns: Sequence[ObfuscatedPattern] = field(default_factory=list)
    # tuple[tuple[int, int, int], ...] for catalog entries [C]
    catalog: tuple[tuple[int, int, int], ...] = ()
