from __future__ import annotations

# module: prominence.core.features.teleport.map_groups
# init VA: 0x1818eff10
# Map group metadata — actual map data lives in maps_ani/bcu/neutral/outer.py and t_a..t_g.py

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class MapGroup:
    title: str
    chip_title: str
    maps: list[int] = field(default_factory=list)


@dataclass
class Step:
    map_id: int
    group: MapGroup


_owners: dict[int, MapGroup] = {}


def group_of(map_id: int) -> Optional[MapGroup]:
    return _owners.get(map_id)


def step_of(map_id: int) -> Optional[Step]:
    g = _owners.get(map_id)
    if g is None:
        return None
    return Step(map_id=map_id, group=g)


def ordered_maps(group: MapGroup) -> list[int]:
    return list(group.maps)


def group_title(map_id: int) -> str:
    g = _owners.get(map_id)
    return g.title if g else ''


def group_chip_title(map_id: int) -> str:
    g = _owners.get(map_id)
    return g.chip_title if g else ''


def from_map(map_id: int) -> Optional[MapGroup]:
    return _owners.get(map_id)


def links(map_id: int) -> list[int]:
    # [I] returns linked map ids for routing
    g = _owners.get(map_id)
    if g is None:
        return []
    return [m for m in g.maps if m != map_id]


def chain(map_id: int) -> list[int]:
    # [I] returns full chain of maps in the group
    g = _owners.get(map_id)
    if g is None:
        return [map_id]
    return list(g.maps)
