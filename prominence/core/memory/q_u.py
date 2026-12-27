# module: prominence.core.memory.q_u
# RE source: runtime.dll, module init VA 0x181ddc160
# Confidence: [C] WeaponShots field names, __post_init__ at line 64; ADV_TYPE_FLOOR/DEGREES_PER_RADIAN/OVERLOAD_SCALE/RELOAD_ADD/RELOAD_SCALE [C]
from __future__ import annotations

import math
from dataclasses import dataclass, field

# [C] confirmed constants
ADV_TYPE_FLOOR      = 0           # [I] exact value
DEGREES_PER_RADIAN  = 57.2957763671875  # [C] 180/pi as float32
OVERLOAD_SCALE      = 1.0         # [I]
RELOAD_ADD          = 0.0         # [I]
RELOAD_SCALE        = 1.0         # [I]


@dataclass
class StatBonuses:  # [I] structure inferred from WeaponShots field names
    volleys: int = 0
    reload_ms: float = 0.0
    per_shot: float = 0.0
    blast_m: float = 0.0
    speed: float = 0.0
    range_m: float = 0.0
    overload_s: float = 0.0
    fire_angle_deg: float = 0.0
    multi_target: bool = False


@dataclass
class BonusCfg:  # [I]
    adv_type: int = ADV_TYPE_FLOOR


@dataclass
class WeaponShots:  # [C] all field names confirmed from binary strings
    base_volleys: int = 0
    bonus_volleys: int = 0
    base_reload_ms: float = 0.0
    base_per_shot: float = 0.0
    base_blast_known: bool = False
    base_blast_m: float = 0.0
    base_multi_target: bool = False
    accuracy: float = 0.0
    fire_angle_deg: float = 0.0
    range_m: float = 0.0
    overload_s: float = 0.0
    reload_ms: float = 0.0
    locks_limited_by_shots: bool = False
    fires_rockets: bool = False
    is_adv: bool = False

    # Computed fields (set in __post_init__)
    effective_volleys: int = field(init=False)
    effective_reload_ms: float = field(init=False)
    interval_s: float = field(init=False)
    real_interval_s: float = field(init=False)

    def __post_init__(self) -> None:  # line 64 [C]
        self.effective_volleys = self.base_volleys + self.bonus_volleys
        raw_reload = self.base_reload_ms * RELOAD_SCALE + RELOAD_ADD
        self.effective_reload_ms = max(raw_reload, 0.0)
        volleys = max(self.effective_volleys, 1)
        # [I] exact formula for interval_s
        if self.base_per_shot > 0.0:
            self.interval_s = self.effective_reload_ms / 1000.0 / volleys
        else:
            self.interval_s = self.effective_reload_ms / 1000.0
        if self.overload_s > 0.0:
            self.real_interval_s = self.interval_s * OVERLOAD_SCALE
        else:
            self.real_interval_s = self.interval_s
