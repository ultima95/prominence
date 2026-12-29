# module: prominence.core.memory.camera_projection
# RE source: runtime.dll, cli_out/write_funcs/camproj_read.annot.c,
#            camproj_collapsed_scales.annot.c, camproj_rebuilt.annot.c
# Confidence: [C] all numeric constants confirmed from decompile
from __future__ import annotations

import math
import struct
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from prominence.core.memory.camera_reader import _CamCfg

# Numeric constants [C] from extracted/numeric_offsets_findings.txt
COLLAPSED_PROJ_Y      = -4.371139e-08   # 1/tan(180°/2) — not a zoom; left as [C]
_PROOF_REL_TOLERANCE  = 0.0001
MIN_PROJECTION_SCALE  = 0.001
MAX_PROJECTION_SCALE  = 100.0

# rebuilt_scales() internal constants [C] — recovered from binary
_SCALE_STEP     = 0.05
_SCALE_FINE     = 0.01
_SCALE_HALF     = 0.5
_SCALE_FOUR     = 4.0
_SCALE_TWO      = 2.0


class ProjectionState(NamedTuple):  # [I] field names inferred from decompile context
    fov:    float
    aspect: float
    proj_x: float
    proj_y: float


def read(reader: object, cfg: _CamCfg) -> ProjectionState:  # [C] function exists; body [I]
    # Reads fov, aspect, proj_x, proj_y via read_bytes/read_f32 and projection_offsets.
    # reader is a MemoryReader; session-relative base is unknown — the cam_slot_from_gm
    # offset is applied from some game-managed camera slot. [I] exact call chain inferred.
    # proj_x offset = cfg.proj_x (224/244/224 by profile [C]); offsets are relative to
    # the camera struct base, not absolute addresses. Base resolution is [I].
    proj_raw = reader.read_bytes(cfg.proj_x, 8)   # [I] base resolution unknown
    proj_x, proj_y = struct.unpack('<ff', proj_raw)
    fov    = reader.read_f32(cfg.view)             # [I]
    aspect = reader.read_f32(cfg.view + 4)         # [I]
    return ProjectionState(fov=fov, aspect=aspect, proj_x=proj_x, proj_y=proj_y)


def rebuilt_scales(fov_rad: float, aspect: float) -> tuple[float, float]:  # [C] exists; body [I]
    # Recomputes proj_x / proj_y from FOV (radians) and aspect ratio.
    # Formula: y = 1/tan(fov/2), x = y/aspect.  Both proj_x and proj_y must be written.
    half_fov = fov_rad * _SCALE_HALF
    t = math.tan(half_fov)
    if t == 0.0:
        t = _SCALE_FINE
    proj_y = 1.0 / t            # [I]
    proj_x = proj_y / aspect    # [I]
    return proj_x, proj_y


def is_collapsed(state: ProjectionState) -> bool:  # [I] helper inferred from pov_projection use
    return abs(state.proj_y - COLLAPSED_PROJ_Y) < _PROOF_REL_TOLERANCE * max(abs(state.proj_y), 1e-10)
