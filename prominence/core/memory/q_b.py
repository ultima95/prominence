# module: prominence.core.memory.q_b
# RE source: runtime.dll, module init VA 0x181d059b0, constants base 0x18538ce20
# Confidence: [C] confirmed by Ghidra decompilation + decoded constants
from __future__ import annotations

from typing import FrozenSet

# Purpose string constants (XOR-decoded from _k._D at runtime)
# [C] from extracted/q_b_write_policy.txt
AGEAR_POV         = 'agear_pov'
AGEAR_PROJECTION  = 'agear_projection'
MISSILE_BLAST     = 'missile_blast'
MISSILE_TURN_RATE = 'missile_turn_rate'
PET_REATTACK      = 'pet_reattack'
ENGINE_SPEED      = 'engine_speed'
SKILL_COOLDOWN    = 'skill_cooldown'
ENGINE_TURN_RATE  = 'engine_turn_rate'
WEAPON_SHOTS      = 'weapon_shots'
TELEPORT          = 'teleport'

# Client key constants [C]
SKYCLIENT      = 'skyclient'
SKYCLIENT_DX11 = 'skyclient_dx11'
DREAMACE       = 'dreamace'

# Default allowed-purpose sets per client [C] from q_b_write_policy.txt
_DEFAULT_ALLOWED: dict[str, frozenset[str]] = {
    SKYCLIENT: frozenset({
        AGEAR_POV, TELEPORT, WEAPON_SHOTS, ENGINE_SPEED, ENGINE_TURN_RATE,
        SKILL_COOLDOWN, PET_REATTACK, MISSILE_TURN_RATE, MISSILE_BLAST,
    }),
    SKYCLIENT_DX11: frozenset({
        AGEAR_PROJECTION, WEAPON_SHOTS, MISSILE_BLAST, MISSILE_TURN_RATE,
        ENGINE_SPEED, ENGINE_TURN_RATE, SKILL_COOLDOWN, PET_REATTACK,
    }),
    DREAMACE: frozenset({
        AGEAR_PROJECTION, SKILL_COOLDOWN, WEAPON_SHOTS, ENGINE_TURN_RATE,
    }),
}

# Module-level state [C]
_frozen: dict[str, frozenset[str]] = {}
_base_holds: dict[str, frozenset[str]] = {}
AM: set[str] = set()  # anticheat-flagged clients; initially empty [C]


def _A8(client: str, excluded: frozenset[str]) -> frozenset[str]:  # line 64 [C]
    base = _DEFAULT_ALLOWED.get(client, frozenset())
    holds = _base_holds.get(client, frozenset())
    frozen = _frozen.get(client, frozenset())
    held = holds | frozen
    return base - excluded - held  # [I] exact subtraction order inferred from decompile


def set_frozen_purposes(client: str, purposes: frozenset[str] | None) -> None:  # line 26 [C]
    if not client or not purposes:
        _frozen.pop(client, None)
        return
    _frozen[client] = frozenset(purposes)


def frozen_purposes(client: str) -> frozenset[str]:  # line 32 [C]
    return _frozen.get(client, frozenset())


def set_base_holds(client: str, holds: frozenset[str] | None) -> None:  # line 38 [C]
    if not holds:
        _base_holds.pop(client, None)
        return
    _base_holds[client] = frozenset(holds)


def _AE(client: str) -> frozenset[str]:  # line 43; returns base-hold set [C]
    return _base_holds.get(client, frozenset())


def has_anticheat(client: str) -> bool:  # line 49 [C]
    return client in AM


def _AF(client: str) -> frozenset[str]:  # line 52; builds allowed set after holds [C]
    return _A8(client, frozenset())


def listed_purposes(client: str) -> frozenset[str]:  # line 56 [C]
    return _A8(client, frozenset())


def held_only_by_freeze(client: str, purpose: str) -> bool:  # line 59 [C]
    if purpose not in _frozen.get(client, frozenset()):
        return False
    return purpose not in _base_holds.get(client, frozenset())


def writes_available(client: str) -> bool:  # line 83 [C]
    return bool(_AF(client))


def is_allowed(client: str, purpose: str) -> bool:  # line 86 [C]
    return purpose in listed_purposes(client)
