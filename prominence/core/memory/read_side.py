# module: prominence.core.memory.read_side
# RE source: runtime.dll, module init VA 0x181df7af0
# Confidence: [C] all function names confirmed; bodies [I]
from __future__ import annotations

import dataclasses
import threading
import time
from typing import Any

# Imports confirmed [C]: native, native_twin, read_host (from _aob_native / native side)


def _last_parts(reader: object) -> tuple:  # line 6 [C]
    # Returns the last read parts from the native reader [I]
    return ()  # [I]


def _middle_parts(reader: object) -> tuple:  # line 10 [C]
    return ()  # [I]


def _parts(reader: object) -> tuple:  # line 14 [C]
    # Assembles read parts into full read result via native_twin and read_host [C]
    return ()  # [I]
