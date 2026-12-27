# module: prominence.core.memory.q_w
# RE source: runtime.dll, module init VA 0x181de4fb0
# Confidence: [C] _TeleportCfg fields node_pos/map_id/complete confirmed; _CFG_BY_PROFILE empty init [C]
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class _TeleportCfg:  # [C]
    node_pos: int   # [C] memory offset for position node
    map_id: int     # [C] memory offset for map id field
    cam: int = 0    # [I] camera offset; present in destination_writes evidence

    @property
    def complete(self) -> bool:  # [C] property confirmed
        return self.node_pos != 0 and self.map_id != 0


# [C] initially empty; populated from signed /api/v1/game-pack GamePack at runtime
_CFG_BY_PROFILE: dict[str, _TeleportCfg] = {}
