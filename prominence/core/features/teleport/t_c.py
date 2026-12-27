from __future__ import annotations

# module: prominence.core.features.teleport.t_c
# init VA: 0x18191dd80
# Native-twin helper layer over q_w._TeleportCfg / teleport_offsets.
# destination_writes() returns write entries — actual write_f32 calls are in t_a._jump.

import struct
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from prominence.core.features.teleport.types import Waypoint

# Lazy import to avoid circular
def _q_w():
    from prominence.core.memory import q_w
    return q_w


_CFG_BY_PROFILE: dict = {}  # populated at module init from q_w._CFG_BY_PROFILE


def supports(profile_key: str) -> bool:  # line 11, body 0x181918f90
    return profile_key in _q_w()._CFG_BY_PROFILE


def ship_instance(session: object) -> int:  # line 15, body 0x181919380
    # reads ship instance address from session [I]
    cfg = _q_w()._CFG_BY_PROFILE.get(session.profile_key)  # [I]
    if cfg is None:
        return 0
    return session.memory.read_i32(session.module_base + cfg.node_pos)  # [I]


def read_map_id(session: object, reader: object) -> int:  # line 25, body 0x181919cc0
    cfg = _q_w()._CFG_BY_PROFILE.get(session.profile_key)  # [I]
    if cfg is None:
        raise RuntimeError('no teleport cfg for profile')
    raw = reader.read_bytes(session.module_base + cfg.map_id, 4)  # [C] map_id IS the offset
    return struct.unpack('<i', raw)[0]


def read_nation(session: object, reader: object) -> int:  # line 35, body 0x18191a660
    cfg = _q_w()._CFG_BY_PROFILE.get(session.profile_key)  # [I]
    if cfg is None:
        return 0
    # [I] nation offset not in _TeleportCfg — field unknown; using 0 fallback
    nation_offset = getattr(cfg, 'nation', 0)
    if not nation_offset:
        return 0
    raw = reader.read_bytes(session.module_base + nation_offset, 4)  # [I]
    return struct.unpack('<i', raw)[0]


def read_spot(session: object, reader: object) -> tuple:  # line 46, body 0x18191b1e0
    cfg = _q_w()._CFG_BY_PROFILE.get(session.profile_key)  # [I]
    if cfg is None:
        raise RuntimeError('no teleport cfg for profile')
    raw = reader.read_bytes(session.module_base + cfg.node_pos, 12)  # [I]
    return struct.unpack('<fff', raw)


def read_position(session: object, reader: object) -> tuple:  # line 59, body 0x18191c500
    # reads <fff via reader.read_bytes/struct.unpack with node_pos/_CFG_BY_PROFILE [C]
    cfg = _q_w()._CFG_BY_PROFILE.get(session.profile_key)  # [I]
    if cfg is None:
        raise RuntimeError('no teleport cfg for profile')
    raw = reader.read_bytes(session.module_base + cfg.node_pos, 12)
    return struct.unpack('<fff', raw)


def destination_writes(session: object, waypoint: 'Waypoint') -> list[tuple[int, float]]:  # line 69, body 0x18191d090
    # builds destination write entries from profile teleport config
    # (_CFG_BY_PROFILE, node_pos, pos, cam)
    # does NOT call write_* — entries returned to t_a._jump which does ctx.writes.write_f32 [C]
    cfg = _q_w()._CFG_BY_PROFILE.get(session.profile_key)  # [I]
    if cfg is None:
        return []
    wx, wy, wz = waypoint.position
    base = session.module_base  # [I]
    entries = [
        (base + cfg.node_pos + 0, wx),   # [I] x offset
        (base + cfg.node_pos + 4, wy),   # [I] y offset
        (base + cfg.node_pos + 8, wz),   # [I] z offset
    ]
    return entries
