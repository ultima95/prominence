from __future__ import annotations

# module: prominence.core.features.teleport.native_side
# init VA: 0x181906ba0
# Small shim — real destination write hooks live in _aob_native:
#   teleport_destination_writes, teleport__jump, town_write_original_before_town
# [I] exact A0 body unknown; SimpleNamespace used as lightweight container

from types import SimpleNamespace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass


def A0(native_twin: object, map_list_host: object) -> SimpleNamespace:  # line 5
    return SimpleNamespace(
        native_twin=native_twin,
        map_list_host=map_list_host,
    )
