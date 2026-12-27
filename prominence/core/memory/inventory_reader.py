# module: prominence.core.memory.inventory_reader
# RE source: runtime.dll, module init VA 0x181c212f0
# Confidence: [C] class names, method names, line numbers; fields [I]
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class InventoryCfg:  # line 20 [C]
    # Memory layout configuration for inventory reader [I]
    base_offset: int = 0       # [I]
    slot_size: int = 0         # [I]
    max_slots: int = 0         # [I]


def category_label(category: int) -> str:  # line 73 [C]
    # Returns display label for inventory category [I]
    return str(category)  # [I]


@dataclass
class ItemBonus:  # line 81 [C]
    # Bonus value on an inventory item [I]
    key: str = ''        # [I]
    value: float = 0.0   # [I]


@dataclass
class ItemRecord:  # line 90 [C]
    # A single inventory item read from memory [I]
    slot: int = 0              # [I]
    item_id: int = 0           # [I]
    quantity: int = 0          # [I]
    bonuses: list[ItemBonus] = field(default_factory=list)  # [I]


@dataclass
class InventorySnapshot:  # line 151 [C]
    # Full inventory snapshot from memory [I]
    items: list[ItemRecord] = field(default_factory=list)  # [I]
    capacity: int = 0  # [I]
