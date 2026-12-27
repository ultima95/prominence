# module: prominence.core.process.session_skills
# RE source: runtime.dll, module init VA 0x182469f10, constants base 0x1853bccb0
# Confidence: [C] class name, all method names/lines, imports, constant names confirmed
#             [I] method bodies, constant values
from __future__ import annotations

import dataclasses
import logging
from typing import Any

from prominence.core.process.session_constants import (  # [C] names; values from session_constants
    _SKILL_DISCOVERY_EVERY,
    _SKILL_DISCOVERY_FAST_TRIES,
    _OVERHEAT_FROM_SKILL_HOP,
    _AOB_OVERHEAT_DESC,
)

_log = logging.getLogger(__name__)


class SessionSkillsMixin:  # [C] class name; no line confirmed for class itself

    # Constant names [C]; values imported from session_constants (single source of truth)
    _SKILL_DISCOVERY_EVERY = _SKILL_DISCOVERY_EVERY
    _SKILL_DISCOVERY_FAST_TRIES = _SKILL_DISCOVERY_FAST_TRIES
    _AOB_OVERHEAT_DESC = _AOB_OVERHEAT_DESC
    _OVERHEAT_FROM_SKILL_HOP = _OVERHEAT_FROM_SKILL_HOP

    def set_entries(self, entries: Any) -> None:  # line 25 [C]
        # [I] stores skill entries (CheatEntry list)
        self._entries = entries  # type: ignore[attr-defined]

    def set_profile(self, profile: Any) -> None:  # line 33 [C]
        # [I] stores game profile; triggers _select_profile
        self._profile = profile  # type: ignore[attr-defined]
        self._select_profile()

    def _select_profile(self) -> None:  # line 41 [C]
        # [I] picks the matching profile from ALL_PROFILES; calls _adopt_game_pack if needed
        pass

    def follow_game_pack(self, pack: Any) -> None:  # line 64 [C]
        # [I] adopts a new signed GamePack; calls _adopt_game_pack [C]
        self._adopt_game_pack(pack)

    def _adopt_game_pack(self, pack: Any) -> None:  # line 81 [C]
        # [I] unpacks skill entries, offsets, etc from signed GamePack
        pass

    def available_descriptions(self) -> list[Any]:  # line 115 [C]
        # [I]
        return []

    def _recompute_active_entries(self) -> None:  # line 118 [C]
        # [I] recomputes active skill entries from gear/profile state
        pass

    def _walk_skill_tree(self) -> None:  # line 126 [C]
        # [I] walks the in-memory skill tree to discover skill nodes
        pass

    def _build_skill_cache(self) -> None:  # line 147 [C]
        # [I] builds internal skill-node address cache
        pass

    def skill_node_addresses(self) -> dict[str, int]:  # line 167 [C]
        # [I]
        return {}

    def learned_skill_names(self) -> list[str]:  # line 172 [C]
        # [I]
        return []

    def _rebuild_skill_cache(self) -> None:  # line 177 [C]
        # [I]
        pass

    def _read_gear_from_memory(self) -> Any:  # line 180 [C]
        # [I]
        return None

    def _warn_skill_head_unresolved(self) -> None:  # line 186 [C]
        # [I]
        pass

    def _invalidate_skill_offsets(self) -> None:  # line 193 [C]
        # [I]
        pass

    def _discover_skill_offsets(self) -> None:  # line 202 [C]
        # [I] uses AOB scan to discover skill head / tree offsets
        pass

    def _apply_overheat_override(self) -> None:  # line 223 [C]
        # [I] applies overheat AOB override; uses _AOB_OVERHEAT_DESC [C]
        pass
