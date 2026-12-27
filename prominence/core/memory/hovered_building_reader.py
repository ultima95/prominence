# module: prominence.core.memory.hovered_building_reader
# RE source: runtime.dll, extracted/numeric_offsets_findings.txt + SOURCE_RECOVERY.md §5
# Confidence: [C] _BAKED values confirmed for skyclient_dx11
from __future__ import annotations

from typing import NamedTuple


class _BuildingOffsets(NamedTuple):
    hover_offset: int   # [I] field names inferred
    info_offset: int    # [I]


# [C] confirmed from binary
_BAKED: dict[str, _BuildingOffsets] = {
    'skyclient_dx11': _BuildingOffsets(179376, 2176),  # [C]
}


def offsets_for(profile_key: str) -> _BuildingOffsets | None:  # [I]
    return _BAKED.get(profile_key)
