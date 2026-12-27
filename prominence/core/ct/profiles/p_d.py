from __future__ import annotations

from prominence.core.ct.game_profile import GameProfile

SF_MAIN_PROCESS = 'SF_Main.exe'  # [C] confirmed from binary strings
RENDERER_D3D9 = 'dx9'  # [I]

# [C] confirmed: blocks_python=True, expected_client_version='5.5.0.59', renderer D3D9
p_d = GameProfile(
    key='dreamace',
    process_name=SF_MAIN_PROCESS,
    anticheat=False,  # [I]
    blocks_python=True,  # [C]
    expected_client_version='5.5.0.59',  # [C]
    renderer=RENDERER_D3D9,
)
