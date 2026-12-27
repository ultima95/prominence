from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class TravelStatus(Enum):
    OK = 'OK'
    ARRIVED = 'ARRIVED'
    DID_NOT_LAND = 'DID_NOT_LAND'
    FAILED = 'FAILED'
    NOT_PERMITTED = 'NOT_PERMITTED'
    RUNNING = 'RUNNING'
    TIMEOUT = 'TIMEOUT'
    UNEXPECTED_MAP = 'UNEXPECTED_MAP'
    UNREADABLE = 'UNREADABLE'
    WRONG_MAP = 'WRONG_MAP'


class JumpResult(Enum):
    OK = 'OK'
    WRONG_MAP = 'WRONG_MAP'
    UNREADABLE = 'UNREADABLE'
    NOT_PERMITTED = 'NOT_PERMITTED'
    DID_NOT_LAND = 'DID_NOT_LAND'


class Gate(Enum):  # [I]
    OPEN = 'open'
    EVENT_GATED = 'event_gated'


class MapNode:  # [I]
    map_id: int
    links: list[int]


@dataclass
class Waypoint:
    map_id: int
    position: tuple  # (x, y, z) float32 coords
    nation: Optional[int] = None


@dataclass
class TravelRun:
    status: TravelStatus
    waypoint: Optional[Waypoint] = None  # [I]
    hops: int = 0  # [I]


class TravelFailure(Exception):
    pass
