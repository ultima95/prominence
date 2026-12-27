# module: prominence.core.ct.builtin_entries
# RE source: runtime.dll, module init VA 0x180cdf390
# Confidence: [C] all function names, type/group strings, address tag constants confirmed
from __future__ import annotations

from prominence.core.ct.types import AddressExpr, CheatEntry, ValueType

# Value type tag constants [C]
DOUBLE = 'DOUBLE'
DWORD  = 'DWORD'
FLOAT  = 'FLOAT'
PYTHON = 'PYTHON'
STRING = 'STRING'

# Group tag constants [C]
SKILL_CATALOG = 'SKILL_CATALOG'

# Address expression tag constants [C]
_A        = '_A'
_B        = '_B'
_DBL      = '_DBL'
_FLT      = '_FLT'
_GAMEMAIN = '_GAMEMAIN'
_GP_GAME  = '_GP_GAME'
_GP_POV   = '_GP_POV'
_GP_SCENE = '_GP_SCENE'
_GP_VITAL = '_GP_VITAL'
_I32      = '_I32'
_IFACE    = '_IFACE'
_POV      = '_POV'
_SHUTTLE  = '_SHUTTLE'
_STR      = '_STR'


class InfoRow:  # [C] referenced in module strings; structure [I]
    pass


def _e(key: str, value_type: str, expr: AddressExpr) -> CheatEntry:  # line 24 [C]
    vt = ValueType(value_type) if value_type in ValueType._value2member_map_ else ValueType.UNKNOWN
    return CheatEntry(key=key, value_type=vt, expr=expr)  # [I]


def _catalog_skill_entries(profile: object) -> list[CheatEntry]:  # line 27 [C]
    # Build skill catalog entries for the given game profile [I]
    return []  # [I] populated from GamePack SKILL_CATALOG at runtime


def _info_entries(profile: object) -> list[CheatEntry]:  # line 45 [C]
    # Build player info/vitals entries: 'Player Info', 'Player Vital Group' [C]
    return []  # [I]


def _build(profile: object) -> dict[str, list[CheatEntry]]:  # line 48 [C]
    return {
        'Player Info': _info_entries(profile),         # [C] key string
        'Player Vital Group': _info_entries(profile),  # [C] key string
        SKILL_CATALOG: _catalog_skill_entries(profile),
    }  # [I] exact grouping


def load(profile: object) -> dict[str, list[CheatEntry]]:  # line 57 [C]
    return _build(profile)  # [I]
