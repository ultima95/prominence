from __future__ import annotations

# module: prominence.core.features.teleport.t_b
# init VA: 0x1819178d0
# Small helper — captures current waypoint, no write_* calls.

from typing import TYPE_CHECKING

from prominence.core.features.teleport.types import Waypoint
from prominence.core.features.teleport import t_c, t_e  # noqa: F401

if TYPE_CHECKING:
    pass


def capture_current(session: object, native_twin: object, profile_key: str, reader: object) -> Waypoint:  # line 8
    map_id = t_c.read_map_id(session, reader)
    position = t_c.read_position(session, reader)
    nation = t_c.read_nation(session, reader)  # [I]
    return Waypoint(map_id=map_id, position=position, nation=nation)


def as_source(waypoint: Waypoint) -> dict:  # line 19
    return {
        'map_id': waypoint.map_id,
        'position': waypoint.position,
        'nation': waypoint.nation,
    }
