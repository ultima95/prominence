from __future__ import annotations

import logging
import os
from typing import Optional

from prominence.core.memory import q_b as write_policy
from prominence.core.services.write_service import Win32WriteService, WriteService

_log = logging.getLogger(__name__)

# Purpose constants [C] confirmed from q_b write policy evidence
POV_PURPOSE = 'agear_pov'
CAMERA_PROJECTION_PURPOSE = 'agear_projection'
TELEPORT_PURPOSE = 'teleport'
WEAPON_SHOTS_PURPOSE = 'weapon_shots'
ENGINE_SPEED_PURPOSE = 'engine_speed'
ENGINE_TURN_RATE_PURPOSE = 'engine_turn_rate'
SKILL_COOLDOWN_PURPOSE = 'skill_cooldown'
PET_REATTACK_PURPOSE = 'pet_reattack'
MISSILE_TURN_RATE_PURPOSE = 'missile_turn_rate'
MISSILE_BLAST_PURPOSE = 'missile_blast'

# [I] entitlement codes checked during write service construction
_ENTITLEMENT_CODES: frozenset[str] = frozenset()


def build_pov_write_service(session) -> Optional[WriteService]:  # line 110
    return _build_write_service(session, POV_PURPOSE)


def build_camera_projection_write_service(session) -> Optional[WriteService]:  # line 113
    return _build_write_service(session, CAMERA_PROJECTION_PURPOSE)


def build_fast_travel_write_service(session, **kwargs) -> Optional[WriteService]:  # line 116
    return _build_write_service(session, TELEPORT_PURPOSE, **kwargs)


def build_weapon_shots_write_service(session, **kwargs) -> Optional[WriteService]:  # line 119
    return _build_write_service(session, WEAPON_SHOTS_PURPOSE, **kwargs)


def build_engine_speed_write_service(session, **kwargs) -> Optional[WriteService]:  # line 122
    return _build_write_service(session, ENGINE_SPEED_PURPOSE, **kwargs)


def build_engine_turn_rate_write_service(session, **kwargs) -> Optional[WriteService]:  # line 125
    return _build_write_service(session, ENGINE_TURN_RATE_PURPOSE, **kwargs)


def build_skill_cooldown_write_service(session, **kwargs) -> Optional[WriteService]:  # line 128
    return _build_write_service(session, SKILL_COOLDOWN_PURPOSE, **kwargs)


def build_pet_reattack_write_service(session, **kwargs) -> Optional[WriteService]:  # line 131
    return _build_write_service(session, PET_REATTACK_PURPOSE, **kwargs)


def build_missile_turn_rate_write_service(session, **kwargs) -> Optional[WriteService]:  # line 134
    return _build_write_service(session, MISSILE_TURN_RATE_PURPOSE, **kwargs)


def build_missile_blast_write_service(session, **kwargs) -> Optional[WriteService]:  # line 137
    return _build_write_service(session, MISSILE_BLAST_PURPOSE, **kwargs)


def _build_write_service(session, purpose: str, **kwargs) -> Optional[WriteService]:  # line 140
    holder = getattr(session, 'holder', None)
    if holder is None:
        _log.warning('write service for %s refused: no session holder', purpose)
        return None

    profile = getattr(session, 'profile', None)
    if profile is None:
        return None

    client_key: str = profile.key

    if not write_policy.is_allowed(client_key, purpose):
        return None

    # [I] entitlement/env checks
    _debug = bool(os.environ.get('PROMINENCE_DEBUG_WRITES'))

    def _pid_provider() -> Optional[int]:  # [I]
        return getattr(session, 'pid', None)

    return Win32WriteService(
        client_key=client_key,
        pid_provider=_pid_provider,
        purpose=purpose,
    )
