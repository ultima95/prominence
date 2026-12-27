# module: prominence.core.memory.modules
# RE source: runtime.dll, module init VA 0x181c834f0
# Confidence: [C] all function names confirmed
from __future__ import annotations


def AB(process_handle: int) -> list:  # line 15 [C] — enumerate loaded modules
    # Enumerates all loaded module entries for a process via PEB [I]
    raise NotImplementedError  # [I]


def A3(process_handle: int, module_name: str) -> int | None:  # line 22 [C] — find module base
    # Returns base address of a named module in the target process [I]
    raise NotImplementedError  # [I]


def _get_peb_address(process_handle: int) -> int | None:  # line 35 [C]
    # Read PEB address via NtQueryInformationProcess [I]
    raise NotImplementedError  # [I]
