# module: prominence.core.memory.q_h
# RE source: runtime.dll, module init VA 0x181d7d3b0
# Confidence: [C] all class/function names and LiveBonuses field names confirmed
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


def ammo_chains(session: object) -> list:  # line 26 [C]
    raise NotImplementedError  # [I]


@dataclass
class ShipControllerCfg:  # line 39 [C]
    # Configuration for ship weapon controller reading [I]
    pass  # [I]


def controller_hints(profile_key: str) -> object:  # line 43 [C]
    return None  # [I]


@dataclass
class LiveBonuses:  # line 56 [C]
    # Live weapon bonus values read from memory
    # All field names confirmed [C] from SOURCE_RECOVERY §8.5.1 write targets
    volleys: int = 0
    reload_ms: float = 0.0
    per_shot: float = 0.0
    speed: float = 0.0
    range_m: float = 0.0
    overload_s: float = 0.0
    fire_angle_rad: float = 0.0
    multi_target: bool = False
    blast_m: float = 0.0
    bonus: float = 0.0


def read_live_bonuses(session: object, controller: object) -> LiveBonuses:  # line 67 [C]
    raise NotImplementedError  # [I]


def _read_channels(session: object, controller: object) -> dict:  # line 71 [C]
    raise NotImplementedError  # [I]


def read_reload_channel(session: object, controller: object) -> float | None:  # line 90 [C]
    raise NotImplementedError  # [I]


def _read_item_id(reader: object, addr: int) -> int | None:  # line 96 [C]
    raise NotImplementedError  # [I]


def read_slot_ids(session: object) -> list[int]:  # line 104 [C]
    raise NotImplementedError  # [I]


def supports(profile_key: str) -> bool:  # line 116 [C]
    return False  # [I]


def template_looks_sane(template: object) -> bool:  # line 123 [C]
    return False  # [I]


def _clean_name(raw: bytes) -> str:  # line 129 [C]
    return raw.split(b'\x00', 1)[0].decode('utf-8', errors='replace')  # [I]


def _read_name(reader: object, addr: int) -> str | None:  # line 132 [C]
    raise NotImplementedError  # [I]


def read_weapons(session: object) -> list:  # line 135 [C]
    raise NotImplementedError  # [I]


def read_weapons_detailed(session: object) -> list:  # line 138 [C]
    raise NotImplementedError  # [I]


@dataclass
class Walked:  # line 165 [C]
    # Result of walking weapon tree [I]
    address: int = 0      # [I]
    item_id: int = 0      # [I]


def _walk_to_item(reader: object, addr: int) -> Optional[Walked]:  # line 170 [C]
    raise NotImplementedError  # [I]


def _log_port_dump(session: object, addr: int) -> None:  # line 183 [C]
    pass  # [I]


def _log_item_dump(session: object, addr: int) -> None:  # line 200 [C]
    pass  # [I]
