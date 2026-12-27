from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class GameProfile:
    key: str
    process_name: str
    anticheat: bool = False
    blocks_python: bool = False  # [C] confirmed for dreamace
    expected_client_version: Optional[str] = None
    renderer: Optional[str] = None  # [I] e.g. 'dx9', 'dx11'
    reads_via_driver: bool = False  # [I] driver-read mode flag
