from __future__ import annotations

# module: prominence.core.features.teleport.t_e
# init VA: 0x18192ae30
# Validation and map tables — no direct memory writes.

from typing import TYPE_CHECKING

from prominence.core.features.teleport.types import Gate, MapNode, Waypoint

# Map sets populated at init from maps_ani/bcu/neutral/outer modules
ANI_MAPS: frozenset = frozenset()
BCU_MAPS: frozenset = frozenset()
NEUTRAL_MAPS: frozenset = frozenset()
OUTER_MAPS: frozenset = frozenset()
ANI_UNMAPPED: frozenset = frozenset()
BCU_UNMAPPED: frozenset = frozenset()
NEUTRAL_UNMAPPED: frozenset = frozenset()
OUTER_UNMAPPED: frozenset = frozenset()
KNOWN_UNMAPPED: frozenset = frozenset()

EVENT_GATED: frozenset = frozenset()


def _init_maps() -> None:  # [I] called at module load
    global ANI_MAPS, BCU_MAPS, NEUTRAL_MAPS, OUTER_MAPS
    global ANI_UNMAPPED, BCU_UNMAPPED, NEUTRAL_UNMAPPED, OUTER_UNMAPPED
    global KNOWN_UNMAPPED, EVENT_GATED
    try:
        from prominence.core.features.teleport import maps_ani, maps_bcu, maps_neutral, maps_outer
        ANI_MAPS = frozenset(maps_ani.MAPS)
        BCU_MAPS = frozenset(maps_bcu.MAPS)
        NEUTRAL_MAPS = frozenset(maps_neutral.MAPS)
        OUTER_MAPS = frozenset(maps_outer.MAPS)
        ANI_UNMAPPED = frozenset(getattr(maps_ani, 'UNMAPPED', ()))
        BCU_UNMAPPED = frozenset(getattr(maps_bcu, 'UNMAPPED', ()))
        NEUTRAL_UNMAPPED = frozenset(getattr(maps_neutral, 'UNMAPPED', ()))
        OUTER_UNMAPPED = frozenset(getattr(maps_outer, 'UNMAPPED', ()))
        KNOWN_UNMAPPED = ANI_UNMAPPED | BCU_UNMAPPED | NEUTRAL_UNMAPPED | OUTER_UNMAPPED
        EVENT_GATED = frozenset(getattr(maps_ani, 'EVENT_GATED', ()))
    except ImportError:
        pass


def validate(waypoint: Waypoint, profile_key: str) -> bool:  # line 18
    all_maps = ANI_MAPS | BCU_MAPS | NEUTRAL_MAPS | OUTER_MAPS
    return waypoint.map_id in all_maps


def has_no_way_out(map_id: int, profile_key: str) -> bool:  # line 37
    return map_id in KNOWN_UNMAPPED


def waypoints_on(map_id: int, profile_key: str) -> list[Waypoint]:  # line 41
    # [I] returns pre-defined waypoints for the map
    return []


_init_maps()
