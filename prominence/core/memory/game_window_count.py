# module: prominence.core.memory.game_window_count
# RE source: runtime.dll, extracted/numeric_offsets_findings.txt + SOURCE_RECOVERY.md §5
# Confidence: [C] _CHARACTER_INFO_OPEN_BY_PROFILE values confirmed; MAX_SANE [C]
from __future__ import annotations

# [C] confirmed from binary: profile-keyed window count offsets
_CHARACTER_INFO_OPEN_BY_PROFILE: dict[str, int] = {
    'skyclient_dx11': 9176,  # [C]
    'dreamace': 9392,        # [C]
}

MAX_SANE: int = 200  # [C]


def character_info_open_offset(profile_key: str) -> int | None:  # [I]
    return _CHARACTER_INFO_OPEN_BY_PROFILE.get(profile_key)
