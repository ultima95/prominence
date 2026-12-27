# module: prominence.core.memory.q_e
# RE source: runtime.dll, module init VA 0x181d356b0
# Confidence: [C] all class/function names confirmed
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class WriteOp:  # line 21 [C]
    # A pending memory write operation for engine speed [I]
    address: int                # [I]
    value: float                # [I]
    write_type: str = 'f64'     # [I] 'f32', 'f64' or 'i32'


@dataclass
class SpeedCfg:  # line 27 [C]
    # Engine speed configuration [I]
    base_offset: int            # [I]
    boost_offset: int = 0       # [I]
    ground_offset: int = 0      # [I]


@dataclass
class EngineSpeed:  # line 52 [C]
    # Engine speed state [I]
    base: float                 # [I]
    boost: float = 0.0          # [I]
    ground: float = 0.0         # [I]

    def stats(self) -> dict:         # line 37 [C]
        return {'base': self.base, 'boost': self.boost, 'ground': self.ground}

    def complete(self) -> bool:      # line 43 [C]
        return self.base > 0

    def has_effective(self) -> bool: # line 46 [C]
        return self.base > 0 or self.boost > 0
