# module: prominence.core.gamestate.gear
# RE source: runtime.dll, module init VA 0x181982950
# Confidence: [C] all gear key/display strings, function names, constant names confirmed
from __future__ import annotations

import logging

_log = logging.getLogger(__name__)

# Gear type filter keys [C]
GEAR_FILTER_KEYS: tuple[str, ...] = ('agear', 'bgear', 'igear', 'mgear')  # [C]
UNKNOWN_GEAR_KEY = 'unknown'  # [C]

# Gear display strings [C]
GEAR_TYPE_DESCRIPTION: dict[str, str] = {
    'agear': 'A-GEAR',  # [C]
    'bgear': 'B-GEAR',  # [C]
    'igear': 'I-GEAR',  # [C]
    'mgear': 'M-GEAR',  # [C]
}

# Address expression tags used in gear resolution [C]
_A = '_A'
_B = '_B'
_C = '_C'
_D = '_D'

# [I] bit-to-gear mapping — bit positions inferred
_BIT_TO_GEAR: dict[int, str] = {
    1: 'agear',  # [I]
    2: 'bgear',  # [I]
    4: 'igear',  # [I]
    8: 'mgear',  # [I]
}
_KEY_OF_GEAR: dict[str, int] = {v: k for k, v in _BIT_TO_GEAR.items()}

_warned_multi: bool = False  # [C] one-time multi-gear warning flag


def filter_key(session: object) -> str:  # line 17 [C]
    # [I] reads gear bits from session and returns filter key
    bits = getattr(session, 'gear_bits', 0)  # [I]
    return parse_filter(bits)


def parse_filter(raw: int) -> str:  # line 20 [C]
    # [I] parse raw gear bits to filter key string
    return gear_from_bits(raw)


def gear_from_bits(bits: int) -> str:  # line 25 [C]
    global _warned_multi
    matched = [g for b, g in _BIT_TO_GEAR.items() if bits & b]
    if len(matched) > 1 and not _warned_multi:
        _log.warning('gear_from_bits: multiple gear bits set: 0x%X', bits)  # [I]
        _warned_multi = True
    return matched[0] if matched else UNKNOWN_GEAR_KEY
