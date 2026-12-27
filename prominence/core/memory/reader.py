# module: prominence.core.memory.reader
# RE source: runtime.dll, module init VA 0x181e0d6d0
# Confidence: [C] all class names, Win32 API names, memory constants, error class names confirmed
#             [I] exact NtReadVirtualMemory signature and struct layouts
from __future__ import annotations

import ctypes
import ctypes.wintypes
import logging
import struct
import threading
from typing import Optional

_log = logging.getLogger(__name__)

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

    def read_bytes(self, address: int, size: int) -> bytes:  # [C]
        # [I] uses NtReadVirtualMemory via ctypes
        raise NotImplementedError  # [I]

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

    def AK(self, *args, **kwargs):  # line 60 [C] internal method; exact signature [I]
        raise NotImplementedError  # [I]

    def AL(self, *args, **kwargs):  # line 108 [C] internal method; exact signature [I]
        raise NotImplementedError  # [I]
