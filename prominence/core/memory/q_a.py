# module: prominence.core.memory.q_a
# RE source: runtime.dll, module init VA 0x181cfdfe0, constants base 0x18538ca50
# Confidence: [C] function names, lines, error strings, pack formats confirmed by decompile
from __future__ import annotations

import ctypes
import ctypes.wintypes
import struct

from prominence.core.memory import q_b as write_policy
from prominence.core.memory import q_m as anticheat_watch

# Win32 access rights [C] WriteProcessMemory requires these two
_PROCESS_VM_WRITE     = 0x0020
_PROCESS_VM_OPERATION = 0x0008

_kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)


class WriteNotAllowed(Exception):  # [C] raised by open_process_write
    pass


class OpenProcessWriteError(Exception):  # [C]
    pass


class WriteError(Exception):  # [C]
    pass


def open_process_write(client_key: str, pid: int, purpose: str) -> int:  # line 34 [C]
    if not write_policy.is_allowed(client_key, purpose):
        raise WriteNotAllowed(
            'memory writes are not permitted: client=%s purpose=%s' % (client_key, purpose)
        )
    # anticheat_watch.running checked; exact guard order inferred [I]
    _ = anticheat_watch.running()

    access = _PROCESS_VM_WRITE | _PROCESS_VM_OPERATION
    handle = _kernel32.OpenProcess(access, False, pid)
    if not handle:
        err = ctypes.get_last_error()
        raise OpenProcessWriteError(
            'OpenProcess(pid=%d, access=0x%X) failed: WinError %d' % (pid, access, err)
        )
    return handle


def close_write_handle(handle: int) -> None:  # line 49 [C]
    _kernel32.CloseHandle(handle)


def _A2(handle: int, address: int, data: bytes) -> None:  # line 55 [C]
    size = len(data)
    buf = (ctypes.c_ubyte * size)(*data)              # [C] c_ubyte confirmed from constant blob
    written = ctypes.c_size_t(0)
    ok = _kernel32.WriteProcessMemory(
        handle,
        ctypes.c_void_p(address),
        ctypes.cast(buf, ctypes.c_void_p),            # [C] cast+c_void_p confirmed
        size,
        ctypes.byref(written),
    )
    if not ok:
        err = ctypes.get_last_error()
        raise WriteError(
            'WriteProcessMemory(addr=0x%X, size=%d, written %d) failed: WinError %d'
            % (address, size, written.value, err)
        )


def write_i32(handle: int, address: int, value: int) -> None:  # line 66 [C]
    _A2(handle, address, struct.pack('<i', value))


def write_f32(handle: int, address: int, value: float) -> None:  # line 69 [C]
    _A2(handle, address, struct.pack('<f', value))


def _A8(handle: int, address: int, value: int) -> None:  # line 72 [C]; u16 helper
    _A2(handle, address, struct.pack('<H', value))


def write_f64(handle: int, address: int, value: float) -> None:  # line 75 [C]
    _A2(handle, address, struct.pack('<d', value))
