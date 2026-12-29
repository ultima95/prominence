# module: prominence.core.memory.camera_math
# Camera FOV mathematics and validity check. No ctypes; imports on macOS.
#
# Offsets relative to cam_slot:
#   80   view matrix 4x4 float — do not write [C]
#   208  FOV in radians, read-only [I from ao-4.6/Client/DirectXLib/main/d3dutil.h]
#   212  aspect (width / height), read-only [I]
#   216  near plane [I]
#   220  far plane [I]
#   224  projection _11 horizontal scale — write here [C]
#   244  projection _22 vertical scale — write here [C]
#
# Not confirmed on live SkyClient; offsets 208-220 are [I], others are [C].
from __future__ import annotations

import math
import struct
from typing import Optional

VIEW_MATRIX = 80    # view matrix first element [C] — do not write
FOV_RAD = 208       # FOV in radians [I]
ASPECT = 212        # width / height [I]
NEAR = 216          # near plane [I]
FAR = 220           # far plane [I]
PROJ_X = 224        # projection _11 horizontal scale [C]
PROJ_Y = 244        # projection _22 vertical scale [C]

MIN_FOV_DEG = 1.0
MAX_FOV_DEG = 1000.0    # upside down from 180 to 360, then it repeats every 360

PROJ_33 = 264       # projection _33, depth scale [I]
PROJ_43 = 280       # projection _43, depth shift [I]
PROJ_44 = 284       # projection _44, 0 in the game's own matrix; slides the view back [I]

MIN_DISTANCE = 60.0         # where the game keeps its own camera [I]
MAX_DISTANCE = 1_000_000.0
_BEHIND = 1000.0            # how far behind the real camera things are still drawn

BLOB_SIZE = PROJ_X + 64   # 288 bytes: covers fov..far + full 4x4 projection matrix


def scales(fov_rad: float, aspect: float) -> tuple[float, float]:
    """Return (proj_x, proj_y) for a perspective camera at the given FOV."""
    y = 1.0 / math.tan(fov_rad / 2.0)
    return y / aspect, y


def drawn(raw: bytes) -> tuple[float, float]:
    """(FOV in degrees, distance) the picture is drawn with now, from bytes at the object start."""
    y, back = (struct.unpack_from('<f', raw, o)[0] for o in (PROJ_Y, PROJ_44))
    return math.degrees(2 * math.atan2(1, y)), back + MIN_DISTANCE


def slide(near: float, far: float, distance: float) -> tuple[float, float, float]:
    """Return (_33, _43, _44) that show the view from this far behind the ship.

    MIN_DISTANCE gives the game's own values. The depth range moves along with the view:
    the game's far plane (100000) would otherwise cut everything off.
    """
    back = distance - MIN_DISTANCE
    n, f = max(near, back - _BEHIND), far + back
    depth = f / (f - n)
    return depth, (back - n) * depth, back


def read_lens(reader, cam_slot: int) -> Optional[tuple[float, float]]:
    """Return (fov_rad, aspect) if cam_slot is a valid perspective camera, else None.

    Checks: finite values, 0.2 < fov_rad < 3.0, 0.5 < aspect < 5.0, 0 < near < far,
    off-diagonal zeros, and projection _34 == 1 (column-major element [3][2]).
    [I] — layout inferred from d3dutil.h; not confirmed on live SkyClient.
    """
    try:
        raw = reader.read_bytes(cam_slot, BLOB_SIZE)
    except Exception:
        return None
    return parse_lens(raw)


def parse_lens(raw: bytes) -> Optional[tuple[float, float]]:
    """read_lens for bytes already read from the start of the object."""
    if len(raw) < BLOB_SIZE:
        return None
    try:
        fov_r, aspect, near, far = struct.unpack_from('<4f', raw, FOV_RAD)
        m = struct.unpack_from('<16f', raw, PROJ_X)
    except struct.error:
        return None
    if not all(math.isfinite(v) for v in (fov_r, aspect, near, far) + m):
        return None
    if not (0.2 < fov_r < 3.0 and 0.5 < aspect < 5.0 and 0.0 < near < far):
        return None
    # Off-diagonal elements must be zero
    zeros = [m[i] for i in (1, 2, 3, 4, 6, 7, 8, 9, 12, 13)]   # 15 is set by zoom.py --distance
    if any(zeros):
        return None
    # Projection _34 == 1  (m[11] in row-major 4x4 starting at PROJ_X)
    if not (abs(m[11] - 1.0) < 0.01):
        return None
    return fov_r, aspect
