from __future__ import annotations

from prominence.core.ct.profiles.p_b import p_b, SKYCLIENT_PROCESS, RENDERER_D3D11
from prominence.core.ct.profiles.p_c import p_c
from prominence.core.ct.profiles.p_d import p_d, SF_MAIN_PROCESS, RENDERER_D3D9

ALL_PROFILES = (p_b, p_c, p_d)

PROFILES_BY_KEY = {p.key: p for p in ALL_PROFILES}
