#!/usr/bin/env python3
"""Prominence — Internal Game Developer Tool."""
from __future__ import annotations
import sys
from pathlib import Path

_HERE = Path(__file__).parent.resolve()
_NATIVE_DIR = _HERE / 'prominence' / 'core' / 'memory'
if str(_NATIVE_DIR) not in sys.path:
    sys.path.insert(0, str(_NATIVE_DIR))

from prominence.auth_local import get_local_session
from prominence.game_pack_local import available_packs

def main() -> None:
    print("Prominence — Internal Game Developer Tool")
    print(f"Python {sys.version.split()[0]}")
    s = get_local_session()
    print(f"Session: {s.display_name}  ({len(s.codes)} codes enabled)")
    packs = available_packs(_HERE / 'data' / 'game_packs')
    if packs:
        print(f"Parameter files: {', '.join(packs)}")
    else:
        print("No parameter files in data/game_packs/ — add <profile>_<version>.json to start.")
    print("Phase 1 pipeline ready.")

if __name__ == '__main__':
    main()
