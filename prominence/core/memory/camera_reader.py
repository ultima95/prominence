# module: prominence.core.memory.camera_reader
# RE source: runtime.dll, cli_out/write_funcs/camproj_read.annot.c + mod_inits_annot/camera_reader.c
# Confidence: [C] _CamCfg field order and profile table values confirmed by decompile
from __future__ import annotations

from typing import NamedTuple


class _CamCfg(NamedTuple):  # [C] field order: cam_slot_from_gm, view, proj_x, proj_y
    cam_slot_from_gm: int
    view: int
    proj_x: int
    proj_y: int


# Profile-keyed camera layout offsets [C] from extracted/numeric_offsets_findings.txt
_CFG_BY_PROFILE: dict[str, _CamCfg] = {
    'skyclient':      _CamCfg(-136, 80, 224, 244),
    'skyclient_dx11': _CamCfg(-240, 80, 224, 244),
    'dreamace':       _CamCfg(-128, 80, 224, 244),
}


def cfg(profile_key: str) -> _CamCfg:  # [C]
    return _CFG_BY_PROFILE[profile_key]
