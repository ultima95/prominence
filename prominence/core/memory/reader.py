# module: prominence.core.memory.reader
# RE source: runtime.dll, module init VA 0x181e0d6d0
# Confidence: [C] all class names, Win32 API names, memory constants, error class names confirmed
#             [I] exact NtReadVirtualMemory signature and struct layouts
from __future__ import annotations

import ctypes
import ctypes.wintypes
import logging
import struct
import sys
import threading
from typing import Optional

_log = logging.getLogger(__name__)

if sys.platform != 'win32':
    raise ImportError("MemoryReader requires Windows")

_kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
_ntdll    = ctypes.WinDLL('ntdll',    use_last_error=True)

PROCESS_VM_READ           = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400

# Win32 memory state constants [C]
MEM_COMMIT  = 0x1000
MEM_FREE    = 0x10000
MEM_RESERVE = 0x2000

# Win32 page protection constants [C]
PAGE_EXECUTE           = 0x10
PAGE_EXECUTE_READ      = 0x20
PAGE_EXECUTE_READWRITE = 0x40
PAGE_EXECUTE_WRITECOPY = 0x80
PAGE_GUARD             = 0x100

# MEMORY_BASIC_INFORMATION field name strings [C]
AllocationBase    = 'AllocationBase'    # [C]
AllocationProtect = 'AllocationProtect' # [C]
BaseAddress       = 'BaseAddress'       # [C]

# Win32 API names (all confirmed [C])
# NtReadVirtualMemory, OpenProcess, GetExitCodeProcess, IsWow64Process, CloseHandle


class MemoryReadError(Exception): pass       # [C]
class OpenProcessError(MemoryReadError): pass  # [C]


class AntiCheatRunning(Exception):  # line 38 [C]
    pass


class MemoryReader:  # [C] class implied by usage throughout codebase
    def __init__(self, pid: int, profile_key: str) -> None:  # line 40 [C]
        self._pid = pid
        self._profile_key = profile_key
        self._handle: Optional[int] = None
        self._lock = threading.Lock()  # [C] Lock confirmed from string pool
        self._wow64: Optional[bool] = None  # [I]

        access = PROCESS_VM_READ | PROCESS_QUERY_INFORMATION
        handle = _kernel32.OpenProcess(access, False, pid)
        if not handle:
            raise OpenProcessError(
                f"OpenProcess(pid={pid}) failed: error {ctypes.get_last_error()}"
            )
        self._handle = handle

        wow64 = ctypes.wintypes.BOOL(False)
        _kernel32.IsWow64Process(handle, ctypes.byref(wow64))
        self._wow64 = bool(wow64)

    def read_bytes(self, address: int, size: int) -> bytes:  # [C]
        buf = (ctypes.c_ubyte * size)()
        read = ctypes.c_size_t(0)
        status = _ntdll.NtReadVirtualMemory(
            self._handle,
            ctypes.c_void_p(address),
            buf,
            ctypes.c_size_t(size),
            ctypes.byref(read),
        )
        if status != 0:
            raise MemoryReadError(
                f"NtReadVirtualMemory(addr=0x{address:x}, size={size}) "
                f"NTSTATUS=0x{status & 0xFFFFFFFF:08X}"
            )
        return bytes(buf[:read.value])

    def read_f32(self, address: int) -> float:    # [C]
        return struct.unpack('<f', self.read_bytes(address, 4))[0]

    def read_f64(self, address: int) -> float:    # [C]
        return struct.unpack('<d', self.read_bytes(address, 8))[0]

    def read_i32(self, address: int) -> int:      # [C]
        return struct.unpack('<i', self.read_bytes(address, 4))[0]

    def read_i64(self, address: int) -> int:      # [C]
        return struct.unpack('<q', self.read_bytes(address, 8))[0]

    def read_u8(self, address: int) -> int:       # [C]
        return struct.unpack('<B', self.read_bytes(address, 1))[0]

    def read_u16(self, address: int) -> int:      # [C]
        return struct.unpack('<H', self.read_bytes(address, 2))[0]

    def read_u32(self, address: int) -> int:      # [C]
        return struct.unpack('<I', self.read_bytes(address, 4))[0]

    def read_u64(self, address: int) -> int:      # [C]
        return struct.unpack('<Q', self.read_bytes(address, 8))[0]

    def read_ptr64(self, address: int) -> int:    # [C]
        return self.read_u64(address)

    def read_ascii_z(self, address: int, max_len: int = 256) -> str:
        data = self.read_bytes(address, max_len)
        null_pos = data.find(b'\x00')
        if null_pos >= 0:
            data = data[:null_pos]
        return data.decode('ascii', errors='replace')

    def AK(self, *args, **kwargs):  # line 60 [C] internal method; exact signature [I]
        # used for region scanning
        raise NotImplementedError("AK: not yet implemented")

    def AL(self, *args, **kwargs):  # line 108 [C] internal method; exact signature [I]
        # used for region scanning
        raise NotImplementedError("AL: not yet implemented")

    def close(self) -> None:
        if self._handle:
            _kernel32.CloseHandle(self._handle)
            self._handle = None
