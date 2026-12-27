# module: prominence.core.memory.socket_state_reader
# RE source: runtime.dll, extracted/numeric_offsets_findings.txt + SOURCE_RECOVERY.md §5
# Confidence: [C] per-profile offset values confirmed from binary
from __future__ import annotations

# [C] confirmed from binary — socket state memory offset per profile key
_OFFSET_BY_PROFILE: dict[str, int] = {
    'skyclient': 456,     # [C]
    'skyclient_dx11': 456,  # [C]
    'dreamace': 480,       # [C]
}


def offset_for(profile_key: str) -> int | None:  # [I]
    return _OFFSET_BY_PROFILE.get(profile_key)
