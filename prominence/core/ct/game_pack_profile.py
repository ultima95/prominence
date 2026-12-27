# module: prominence.core.ct.game_pack_profile
# RE source: runtime.dll, module init VA 0x180e2f090
# Confidence: [C] all function names, imports confirmed; bodies [I]
from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

from prominence.core.ct.game_profile import GameProfile

if TYPE_CHECKING:
    from prominence_shared.game_pack import GamePack

# Imports confirmed [C]:
# prominence_shared.game_pack: GamePack, GamePackError
# prominence.core.ct.types: CatalogRow, InfoRow, VitalRow, ValueType


class GamePackError(Exception):  # [C] referenced — may also be re-exported from shared
    pass


def with_game_pack(profile: GameProfile, pack: 'GamePack') -> GameProfile:  # line 23 [C]
    # Merges a signed GamePack into a GameProfile via dataclasses.replace [C pattern]
    # Bodies [I] — exact fields from GamePack mapped to GameProfile fields unknown
    return dataclasses.replace(profile)  # [I]


def filled_profile(profile: GameProfile, pack: 'GamePack') -> GameProfile:  # line 30 [C]
    # Returns profile with all GamePack fields populated [I]
    return with_game_pack(profile, pack)  # [I]
