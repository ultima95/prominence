from __future__ import annotations

# module: prominence.core.features.teleport.t_a
# init VA: 0x18190fec0

import logging
import time
from dataclasses import dataclass, field
from typing import Optional

from prominence.core.features.teleport.types import (
    JumpResult,
    TravelFailure,
    TravelRun,
    TravelStatus,
    Waypoint,
)
from prominence.core.features.teleport import t_c  # noqa: F401 — used at runtime

_log = logging.getLogger(__name__)


@dataclass
class TeleportContext:
    _ctx: object
    _route: list = field(default_factory=list)
    _timeout: float = 15.0  # [I]
    _settle: float = 1.5    # [I]
    _hold_period: float = 0.3  # [I]
    _max_holds: int = 10    # [I]
    _hop: int = 0
    _jumped: bool = False
    _deadline: float = 0.0
    _next_hold: float = 0.0
    _holds: int = 0
    _settled_at: float = 0.0
    _status: TravelStatus = TravelStatus.RUNNING
    writes: object = None          # write service (Win32WriteService)
    profile_key: str = ''
    handle: object = None          # process handle
    module_base: int = 0


def jump(ctx: TeleportContext, waypoint: Waypoint) -> JumpResult:  # line 52
    return _jump(ctx, waypoint)


def _jump(ctx: TeleportContext, waypoint: Waypoint) -> JumpResult:  # line 59
    # body 0x1819083e0 [C]
    profile_key = ctx.profile_key
    if not t_c.supports(profile_key):
        _log.warning('teleport: profile %s not supported', profile_key)
        return JumpResult.NOT_PERMITTED

    try:
        instance = t_c.ship_instance(ctx)
        current_map = t_c.read_map_id(ctx, ctx.handle)
    except Exception as exc:  # [I]
        _log.warning('teleport: unreadable: %s', exc)
        return JumpResult.UNREADABLE

    if waypoint.map_id != current_map:
        _log.warning(
            'teleport refused: on map %s, %r was captured on map %s',
            current_map,
            waypoint,
            waypoint.map_id,
        )
        return JumpResult.WRONG_MAP

    try:
        entries = t_c.destination_writes(ctx, waypoint)
    except Exception as exc:  # [I]
        _log.warning('teleport: could not build destination writes: %s', exc)
        return JumpResult.DID_NOT_LAND  # [I]

    for addr, value in entries:
        try:
            ctx.writes.write_f32(addr, value)
        except Exception as exc:
            _log.warning('teleport: write failed at 0x%X', addr)
            return JumpResult.DID_NOT_LAND  # [I]

    try:
        pos = t_c.read_position(ctx, ctx.handle)
        wx, wy, wz = waypoint.position
        px, py, pz = pos
        dist = ((wx - px) ** 2 + (wy - py) ** 2 + (wz - pz) ** 2) ** 0.5
        if dist > 500.0:  # [I] threshold
            _log.warning(
                'teleport: wrote %r but the ship is still %.0f units away',
                waypoint,
                dist,
            )
            return JumpResult.DID_NOT_LAND
    except Exception:  # [I]
        pass

    return JumpResult.OK
