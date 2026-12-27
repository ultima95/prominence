# module: prominence.core.memory.q_r
# RE source: runtime.dll, module init VA 0x181dc8d30
# Confidence: [C] all function names, constant names; bodies [I]
# Note: 'dreamace' string confirmed → special DreamAce client handling in supports()
from __future__ import annotations

import logging
from typing import Optional

_log = logging.getLogger(__name__)

# Constants [C]
_MONSTER_KIND: dict        = {}   # [C]
_MONSTER_TREE: object      = None  # [C]
_PLAYER_TREE:  object      = None  # [C]
_NODE_KEY: str             = ''    # [I]

# Imports confirmed [C]: entity_scene_reader, entity_stat_block, entity_unit_shift, native_twin


def supports(profile_key: str) -> bool:  # line 13 [C]
    # DreamAce has limited entity reading — 'dreamace' string confirmed [C]
    ...  # [I]


def players(session: object) -> list:  # line 16 [C]
    ...  # [I]


def monsters(session: object) -> list:  # line 29 [C]
    ...  # [I]


def monster_kind(entity: object) -> Optional[str]:  # line 40 [C]
    ...  # [I]


def _walk(tree: object, reader: object) -> list:  # line 49 [C]
    # Walks entity scene tree; uses _NODE_KEY and _PLAYER_TREE/_MONSTER_TREE [I]
    ...  # [I]


def name(entity: object) -> Optional[str]:  # line 69 [C]
    ...  # [I]
