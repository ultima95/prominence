from __future__ import annotations

# module: prominence.core.features.teleport.t_g
# init VA: 0x181936790
# Persistent fast-travel spots — config JSON persistence only, NO process-memory writes.

import json
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from prominence.core.features.teleport.types import Waypoint

_KEY = 'fast_travel_spots_json'  # [C] matches config_defaults.py key
_VERSION = 1                 # [I]
MAX_LABEL = 64               # [I]


def _blank() -> dict:  # line 16
    return {'version': _VERSION, 'spots': {}}


def _read(config: object) -> dict:  # line 19
    raw = getattr(config, 'get', lambda k, d: d)(_KEY, None)  # [I]
    if raw is None:
        return _blank()
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except (ValueError, TypeError):
            return _blank()
    if not isinstance(raw, dict) or raw.get('version') != _VERSION:
        return _blank()
    return raw


def _write(config: object, spots: dict) -> None:  # line 31
    # JSON persistence — NO process-memory writes [C]
    data = {'version': _VERSION, 'spots': spots}
    if hasattr(config, 'set'):
        config.set(_KEY, json.dumps(data))  # [I]


def load(config: object) -> dict:  # line 34
    return _read(config).get('spots', {})


def add(config: object, label: str, waypoint: 'Waypoint') -> None:  # line 43
    label = label[:MAX_LABEL]
    data = _read(config)
    data['spots'][label] = {
        'map_id': waypoint.map_id,
        'position': list(waypoint.position),
        'nation': waypoint.nation,
    }
    _write(config, data['spots'])


def remove(config: object, label: str) -> None:  # line 51
    data = _read(config)
    data['spots'].pop(label, None)
    _write(config, data['spots'])
