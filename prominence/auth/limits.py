# module: prominence_shared.auth.limits
# RE source: runtime.dll, module init VA 0x183f24e20, slot base 0x185490150
# Confidence: [C] all field names, field_key strings, code→field mappings confirmed by Ghidra decompile
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Literal

_log = logging.getLogger(__name__)

# [C] gear key constants
GEARS: tuple[str, ...] = ('A-GEAR', 'B-GEAR', 'I-GEAR', 'M-GEAR')
NO_GEAR = 'NO_GEAR'  # [C]
TOTAL = 'TOTAL'      # [C]
GAME_KEYS: tuple = ()  # [I] populated at runtime from ct


@dataclass
class FieldLimit:  # line 44 [C]
    field_key: str            # [C]
    codes: tuple[str, ...]    # [C] entitlement codes that gate this limit
    gears: tuple[str, ...] | str  # [C] which gears apply; GEARS or NO_GEAR or TOTAL
    is_per_gear: bool = True  # [C]
    allow_lower: bool = False  # [C]
    bounds_only: bool = False  # [C]
    count: int = 0             # [C]
    floor: float = 0.0         # [C]
    headroom: float = 0.0      # [C]
    deg: float = 0.0           # [C] angle limit in degrees (unit string 'deg' or 'deg/s' confirmed)
    add: float = 0.0           # [C] additive bonus limit (unit '%' confirmed)


def _number(value: object, unit: str) -> float:  # line 60 [C]
    # [I] converts a numeric value and unit string ('deg', 'deg/s', '%', etc.) to a float
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0.0


# [C] FIELD_LIMITS: entitlement code → list[FieldLimit]
# All top-level keys confirmed from binary string slots.
# Individual FieldLimit numeric values are [I] — only field_key and codes are [C].
FIELD_LIMITS: dict[str, list[FieldLimit]] = {
    'Special.Engine Mods.Write Speed': [  # [C]
        FieldLimit('engine_speed_min',    codes=('Special.Engine Mods.Write Speed',), gears=GEARS),
        FieldLimit('engine_speed_max',    codes=('Special.Engine Mods.Write Speed',), gears=GEARS),
        FieldLimit('engine_speed_boost',  codes=('Special.Engine Mods.Write Speed',), gears=GEARS),
        FieldLimit('engine_speed_ground', codes=('Special.Engine Mods.Write Speed',), gears=GEARS),
    ],
    'Special.Engine Mods.Write Turn Rate': [  # [C]
        FieldLimit('engine_turn_rate',       codes=('Special.Engine Mods.Write Turn Rate',), gears=GEARS),
        FieldLimit('engine_turn_rate_boost', codes=('Special.Engine Mods.Write Turn Rate',), gears=GEARS),
        FieldLimit('engine_boost_time',      codes=('Special.Engine Mods.Write Turn Rate',), gears=GEARS),
    ],
    'Special.PET Mods.Write Re-attack': [  # [C]
        FieldLimit('pet_reattack', codes=('Special.PET Mods.Write Re-attack',), gears=GEARS, is_per_gear=False),
    ],
    'Special.Skill Mods.Write': [  # [C]
        FieldLimit('skill_cd_hp_heal',          codes=('Special.Skill Mods.Write',), gears=GEARS),
        FieldLimit('skill_cd_shield_heal',       codes=('Special.Skill Mods.Write',), gears=GEARS),
        FieldLimit('skill_cd_team_hp_heal',      codes=('Special.Skill Mods.Write',), gears=GEARS),
        FieldLimit('skill_cd_team_shield_heal',  codes=('Special.Skill Mods.Write',), gears=GEARS),
        FieldLimit('skill_cd_team_atk',          codes=('Special.Skill Mods.Write',), gears=GEARS),
        FieldLimit('skill_cd_team_def',          codes=('Special.Skill Mods.Write',), gears=GEARS),
        FieldLimit('skill_cd_team_eva',          codes=('Special.Skill Mods.Write',), gears=GEARS),
        FieldLimit('skill_cd_overdrive',         codes=('Special.Skill Mods.Write',), gears=GEARS),
        FieldLimit('skill_cd_reverse',           codes=('Special.Skill Mods.Write',), gears=GEARS),
        FieldLimit('skill_cd_turn_around',       codes=('Special.Skill Mods.Write',), gears=GEARS),
    ],
    'Special.Weapon Mods.Write ADV Blast Radius': [  # [C]
        FieldLimit('weapon_adv_blast_radius', codes=('Special.Weapon Mods.Write ADV Blast Radius',), gears=GEARS),
    ],
    'Special.Weapon Mods.Write ADV Fire Angle': [  # [C]
        FieldLimit('weapon_adv_fire_angle', codes=('Special.Weapon Mods.Write ADV Fire Angle',), gears=GEARS),
    ],
    'Special.Weapon Mods.Write ADV Missile Speed': [  # [C]
        FieldLimit('weapon_adv_missile_speed', codes=('Special.Weapon Mods.Write ADV Missile Speed',), gears=GEARS),
    ],
    'Special.Weapon Mods.Write ADV Range': [  # [C]
        FieldLimit('weapon_adv_range', codes=('Special.Weapon Mods.Write ADV Range',), gears=GEARS),
    ],
    'Special.Weapon Mods.Write ADV Re-attack': [  # [C]
        FieldLimit('weapon_adv_reattack', codes=('Special.Weapon Mods.Write ADV Re-attack',), gears=GEARS),
    ],
    'Special.Weapon Mods.Write ADV Shots': [  # [C]
        FieldLimit('weapon_adv_shots', codes=('Special.Weapon Mods.Write ADV Shots',), gears=GEARS),
    ],
    'Special.Weapon Mods.Write ADV Turn Rate': [  # [C]
        FieldLimit('weapon_adv_turn_rate', codes=('Special.Weapon Mods.Write ADV Turn Rate',), gears=GEARS),
    ],
    'Special.Weapon Mods.Write STD Overload': [  # [C]
        FieldLimit('weapon_std_overload', codes=('Special.Weapon Mods.Write STD Overload',), gears=GEARS),
    ],
    'Special.Weapon Mods.Write STD Range': [  # [C]
        FieldLimit('weapon_std_range', codes=('Special.Weapon Mods.Write STD Range',), gears=GEARS),
    ],
    'Special.Weapon Mods.Write STD Re-attack': [  # [C]
        FieldLimit('weapon_std_reattack', codes=('Special.Weapon Mods.Write STD Re-attack',), gears=GEARS),
    ],
    'Special.Weapon Mods.Write STD Shots': [  # [C]
        FieldLimit('weapon_std_shots', codes=('Special.Weapon Mods.Write STD Shots',), gears=GEARS),
    ],
}


def field_keys_of(code: str) -> frozenset[str]:  # [C] function name confirmed
    return frozenset(lim.field_key for lim in FIELD_LIMITS.get(code, []))
