# module: prominence_shared.auth.codes
# RE source: runtime.dll, module init VA 0x183ec1bf0, constants base 0x18548d560
# Confidence: [C] all function names/lines, feature code strings, constant names, config mappings confirmed
#             [I] exact set contents, function bodies, VARIANT_SEP placement logic
from __future__ import annotations

VARIANT_SEP: str = ':'  # [C]

# Feature code hierarchy [C] — full set of leaf and module codes
_RAW_FEATURES: tuple[str, ...] = (
    'READ',                                # [C]
    'Config',                              # [C]
    'Config.Auto Login',                   # [C]
    'Config.Auto Start Game',              # [C]
    'Overlay',                             # [C]
    'Overlay.Attack Warning',              # [C]
    'Overlay.DPS Meter',                   # [C]
    'Overlay.Instructions',                # [C]
    'Overlay.Mothership Board',            # [C]
    'Overlay.Show Collision',              # [C]
    'Overlay.Show Entities',               # [C]
    'Overlay.Show Ready Buffs',            # [C]
    'Skills',                              # [C]
    'Skills.A-GEAR',                       # [C]
    'Skills.B-GEAR',                       # [C]
    'Skills.I-GEAR',                       # [C]
    'Skills.M-GEAR',                       # [C]
    'Special',                             # [C]
    'Special.Engine Mods',                 # [C]
    'Special.Engine Mods.Write Speed',     # [C] from limits.py
    'Special.Engine Mods.Write Turn Rate', # [C] from limits.py
    'Special.PET Mods',                    # [C]
    'Special.PET Mods.Write Re-attack',    # [C] from limits.py
    'Special.Skill Mods',                  # [C]
    'Special.Skill Mods.Write',            # [C] from limits.py
    'Special.Teleport',                    # [C]
    'Special.Weapon Mods',                 # [C]
    'Special.Weapon Mods.Write ADV Blast Radius',  # [C] from limits.py
    'Special.Weapon Mods.Write ADV Fire Angle',    # [C] from limits.py
    'Special.Weapon Mods.Write ADV Missile Speed', # [C] from limits.py
    'Special.Weapon Mods.Write ADV Range',         # [C] from limits.py
    'Special.Weapon Mods.Write ADV Re-attack',     # [C] from limits.py
    'Special.Weapon Mods.Write ADV Shots',         # [C] from limits.py
    'Special.Weapon Mods.Write ADV Turn Rate',     # [C] from limits.py
    'Special.Weapon Mods.Write STD Overload',      # [C] from limits.py
    'Special.Weapon Mods.Write STD Range',         # [C] from limits.py
    'Special.Weapon Mods.Write STD Re-attack',     # [C] from limits.py
    'Special.Weapon Mods.Write STD Shots',         # [C] from limits.py
    'Status',                              # [C]
    'Status.CInfo',                        # [C]
    'Status.Inventory',                    # [C]
    'Status.Inventory.Read',               # [C]
    'Assist.Auto Join Formation',          # [C]
    'Assist.Popups',                       # [C]
)

LEAF_CODES: frozenset[str] = frozenset(
    c for c in _RAW_FEATURES if not any(
        other != c and other.startswith(c + '.') for other in _RAW_FEATURES
    )
)

ALL_CODES: frozenset[str] = frozenset(_RAW_FEATURES)

MODULES: dict[str, frozenset[str]] = {
    c.split('.')[0]: frozenset(x for x in ALL_CODES if x.startswith(c.split('.')[0]))
    for c in ALL_CODES
}

FEATURES: dict[str, frozenset[str]] = {c: frozenset({c}) for c in ALL_CODES}  # [I] simplified

GAME_KEYS: tuple[str, ...] = ('skyclient', 'skyclient_dx11', 'dreamace')  # [I] from profiles

GAMES: dict[str, frozenset[str]] = {k: ALL_CODES for k in GAME_KEYS}  # [I] simplified

GAME_ONLY_CODES: frozenset[str] = frozenset()  # [I]

# Config key → feature code mapping [C] — keys confirmed from binary
CONFIG_TO_CODE: dict[str, str] = {
    'agear_zoom_enabled':              'Special',              # [I] exact code
    'auto_farm_altitude_hold_enabled': 'Special',              # [I]
    'auto_farm_enabled':               'Special',              # [I]
    'auto_farm_home_tab':              'Special',              # [I]
    'auto_farm_low_fuel_return':       'Special',              # [I]
    'auto_farm_map':                   'Special',              # [I]
    'auto_farm_nav_mode':              'Special',              # [I]
    'auto_farm_tap_fire':              'Special',              # [I]
    'auto_join_formation_enabled':     'Assist.Auto Join Formation',  # [I]
    'auto_login_when_disconnected':    'Config.Auto Login',    # [I]
    'auto_start_game':                 'Config.Auto Start Game',  # [I]
    'igear_auto_acrobatic_enabled':    'Skills.I-GEAR',        # [I]
    'igear_auto_overdrive_enabled':    'Skills.I-GEAR',        # [I]
    'igear_auto_reverse_enabled':      'Skills.I-GEAR',        # [I]
}


def is_read_only(code: str) -> bool:  # line 22 [C]
    return code == 'READ' or code.startswith('Status.Inventory.Read')  # [I]


def permissions_of(code: str) -> frozenset[str]:  # line 25 [C]
    # [I] returns all permission codes implied by this code
    return frozenset({code}) | parents_of(code)


def leaf_code(code: str) -> str:  # line 28 [C]
    # [I] returns deepest leaf matching code
    parts = code.rsplit('.', 1)
    return parts[-1] if parts else code


def leaf_codes_of(code: str) -> frozenset[str]:  # line 33 [C]
    return frozenset(c for c in LEAF_CODES if c == code or c.startswith(code + '.'))


def module_of(code: str) -> str:  # line 37 [C]
    return code.split('.')[0]


def feature_of(code: str) -> str:  # line 40 [C]
    parts = code.split('.')
    return parts[1] if len(parts) >= 2 else ''


def permission_of(code: str) -> str:  # line 47 [C]
    # [I] returns READ or WRITE permission string
    return 'READ' if is_read_only(code) else 'WRITE'  # [I]


def features_of(code: str) -> frozenset[str]:  # line 54 [C]
    return frozenset(c for c in ALL_CODES if c.startswith(module_of(code)))


def variant_code(base: str, variant: str) -> str:  # line 65 [C]
    return base + VARIANT_SEP + variant  # [C] uses VARIANT_SEP


def split_code(code: str) -> tuple[str, ...]:  # line 71 [C]
    return tuple(code.split('.'))


def available_on(code: str, game_key: str) -> bool:  # line 79 [C]
    # [I] checks if code is available on the given game profile
    return code in GAMES.get(game_key, frozenset())


def codes_for_game(game_key: str) -> frozenset[str]:  # line 83 [C]
    return GAMES.get(game_key, frozenset())


def parents_of(code: str) -> frozenset[str]:  # line 86 [C]
    # [I] returns all ancestor codes (e.g. 'Special.Weapon Mods' → {'Special'})
    parts = code.split('.')
    result: set[str] = set()
    for i in range(1, len(parts)):
        result.add('.'.join(parts[:i]))
    return frozenset(result)


def implicit_codes(code: str) -> frozenset[str]:  # line 90 [C]
    # [I] returns code plus all parents (codes implicitly granted when code is granted)
    return frozenset({code}) | parents_of(code)
