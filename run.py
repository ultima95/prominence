#!/usr/bin/env python3
"""Prominence — Internal Game Developer Tool."""
from __future__ import annotations

import os
import sys
from pathlib import Path

_HERE = Path(__file__).parent.resolve()
_NATIVE_DIR = _HERE / 'prominence' / 'core' / 'memory'
if str(_NATIVE_DIR) not in sys.path:
    sys.path.insert(0, str(_NATIVE_DIR))

if sys.platform == 'win32':
    _app_dll_dir = _HERE / 'app-3.5.12'
    if _app_dll_dir.exists():
        os.environ['PATH'] = str(_app_dll_dir) + os.pathsep + os.environ.get('PATH', '')


def main() -> None:
    from prominence.ui.main_window import MainWindow
    sys.exit(MainWindow.run(sys.argv))


if __name__ == '__main__':
    main()
