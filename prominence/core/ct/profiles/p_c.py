from __future__ import annotations

import dataclasses

from prominence.core.ct.profiles.p_b import p_b, RENDERER_D3D11

# [C] confirmed: dataclasses.replace(p_b, key='skyclient_dx11', renderer=RENDERER_D3D11, expected_client_version='5.2.6.46')
p_c = dataclasses.replace(
    p_b,
    key='skyclient_dx11',
    renderer=RENDERER_D3D11,
    expected_client_version='5.2.6.46',  # [C]
)
