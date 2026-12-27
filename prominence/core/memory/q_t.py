# module: prominence.core.memory.q_t
# RE source: runtime.dll, module init VA 0x181dcc580
# Confidence: [C] all class names, line numbers confirmed; fields [I]
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TemplateCfg:  # line 16 [C]
    # Configuration for item template reading [I]
    base_offset: int = 0    # [I]
    item_size: int = 0      # [I]

    def __post_init__(self) -> None:  # line 37 [C]
        pass  # [I]


@dataclass
class ItemCfg:  # line 44 [C]
    # Configuration for single item [I]
    id_offset: int = 0      # [I]
    name_offset: int = 0    # [I]
    grade_offset: int = 0   # [I]


@dataclass
class BonusCfg:  # line 64 [C]
    # Bonus configuration for item [I]
    bonus_base: int = 0     # [I]
    bonus_count: int = 0    # [I]
    bonus_stride: int = 0   # [I]


@dataclass
class ControllerCfg:  # line 76 [C]
    # Configuration for item controller [I]
    controller_offset: int = 0  # [I]
    state_offset: int = 0       # [I]
