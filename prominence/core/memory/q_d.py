# module: prominence.core.memory.q_d
# RE source: runtime.dll, module init VA 0x181d28660
# Confidence: [C] all function names confirmed — low-level read path bypassing API hooks
from __future__ import annotations

_freshdll_cache: object = None  # [I]


def AC() -> None: ...  # line 27 [C]
def AK() -> None: ...  # line 39 [C]
def AD() -> None: ...  # line 94 [C]
def AL() -> None: ...  # line 106 [C]
def AE() -> None: ...  # line 114 [C]
def AF() -> None: ...  # line 127 [C]


def read_via_syscall(handle: int, address: int, size: int) -> bytes:  # line 138 [C]
    # Read process memory using direct syscall (bypasses ntdll hooks) [I]
    raise NotImplementedError  # [I]


def read_via_freshdll(handle: int, address: int, size: int) -> bytes:  # line 141 [C]
    # Read process memory using fresh-loaded ntdll copy (bypasses in-memory hooks) [I]
    raise NotImplementedError  # [I]


def freshdll_stub() -> object:  # line 144 [C]
    # Creates/caches fresh ntdll stub for unhooked reads [I]
    global _freshdll_cache
    if _freshdll_cache is None:
        pass  # [I] load fresh copy
    return _freshdll_cache
