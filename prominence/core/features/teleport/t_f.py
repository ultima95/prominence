from __future__ import annotations

# module: prominence.core.features.teleport.t_f
# init VA: 0x181930650
# Crewmate / formation jump — delegates actual write to t_a.jump.

from typing import Optional

from prominence.core.features.teleport.types import JumpResult, Waypoint
from prominence.core.features.teleport.t_a import TeleportContext  # [C] defined in t_a, not types
from prominence.core.features.teleport import t_a


def supported(session: object, native_twin: object) -> bool:  # line 16
    # [I] checks if crewmate/formation jump is available for profile
    return getattr(native_twin, 'formation_supported', lambda: False)()


def crewmates(session: object) -> list:  # line 19
    # [I] returns list of crewmate objects from session
    return getattr(session, 'crewmates', [])


def pick(crewmates_list: list) -> Optional[object]:  # line 27
    # [I] picks the best crewmate target
    return crewmates_list[0] if crewmates_list else None


def jump_to(session: object, waypoint: Waypoint, crewmate: object, ctx: object) -> JumpResult:  # line 33, body 0x18192e390
    # delegates to t_a.jump / _jump [C]
    return t_a.jump(ctx, waypoint)
