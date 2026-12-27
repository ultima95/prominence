from __future__ import annotations

from prominence.core.ct.game_profile import GameProfile

SKYCLIENT_PROCESS = 'SkyClient.exe'  # [C] confirmed from binary strings
RENDERER_D3D11 = 'dx11'  # [I]

p_b = GameProfile(
    key='skyclient',
    process_name=SKYCLIENT_PROCESS,
    anticheat=False,  # [C] confirmed: p_b SkyClient GameProfile anticheat=False
    expected_client_version=None,  # [I]
    renderer=None,  # [I] default renderer
)
