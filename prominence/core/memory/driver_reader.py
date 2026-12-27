# module: prominence.core.memory.driver_reader
# RE source: runtime.dll string pool + aob_native_driver_attach_evidence.txt
# Confidence: [C] DRIVER_READS_UNDER_EAC flag, ready property, all method names, query kind names,
#             _Result field names, read_* method names; [I] IOCTL codes, DeviceIoControl layout, class name
from __future__ import annotations

import ctypes
import logging
import struct
from dataclasses import dataclass
from pathlib import Path

from prominence.core.memory import driver_service

_log = logging.getLogger(__name__)

# [C] Flag read by _aob_native via host.driver.DRIVER_READS_UNDER_EAC attribute lookup.
# Truthy value here tells the native extension that this module supports reading under EAC.
DRIVER_READS_UNDER_EAC: bool = True

# Query kind identifiers [C] — exact numeric codes [I]
_QUERY_PEB   = 0x1  # [I]
_QUERY_WOW64 = 0x2  # [I]
_QUERY_ALIVE = 0x3  # [I]


@dataclass
class _Result:  # [C] all field names from REPORT
    status:      int
    base_address: int
    region_size: int
    state:       int
    protect:     int


class MemoryReadError(Exception):  # [C] from aob_native_strings: 'MemoryReadError'
    pass


class DriverReader:  # [I] class name; methods [C/S]

    def __init__(self) -> None:
        self._handle: int | None = None
        self._pid:    int | None = None

    @property
    def ready(self) -> bool:  # [C] checked by _aob_native via host.driver.ready
        return self._handle is not None

    def authorize(self, pid: int, image_name: str) -> None:  # [C] name + arg names
        # Opens \\.\ProminenceRead via CreateFileW; authorises reads for pid. [C/I]
        _k32 = ctypes.WinDLL('kernel32', use_last_error=True)
        _k32.CreateFileW.restype = ctypes.c_void_p  # 64-bit handle
        _INVALID = ctypes.c_void_p(-1).value
        h = _k32.CreateFileW(
            driver_service.DEVICE_PATH,
            0xC0000000,  # GENERIC_READ | GENERIC_WRITE [I]
            0, None, 3, 0, None,
        )
        if h is None or h == _INVALID:
            raise MemoryReadError(
                'DriverReader.authorize: CreateFileW failed for %s pid=%d' % (image_name, pid)
            )
        self._handle = h
        self._pid = pid
        # DeviceIoControl to register pid [I] — exact IOCTL unknown
        _log.debug('driver authorized pid=%d image=%s', pid, image_name)

    def query_region(self, address: int) -> _Result:  # [C]
        # Issues DeviceIoControl to query the memory region at address. [I]
        if not self._handle:
            raise MemoryReadError('DriverReader.query_region: not authorized')
        # Placeholder — IOCTL layout not recovered [I]
        raise NotImplementedError('query_region: IOCTL codes not recovered')  # [I]

    def process_info(self, query_kind: int) -> _Result:  # [C]
        # query_kind in {_QUERY_PEB, _QUERY_WOW64, _QUERY_ALIVE} [C]
        if not self._handle:
            raise MemoryReadError('DriverReader.process_info: not authorized')
        raise NotImplementedError('process_info: IOCTL codes not recovered')  # [I]

    def read(self, address: int, size: int) -> bytes:  # [C]
        # Issues DeviceIoControl to read `size` bytes from game process at `address`. [I]
        if not self._handle:
            raise MemoryReadError('DriverReader.read: not authorized')
        raise NotImplementedError('read: IOCTL codes not recovered')  # [I]

    # Convenience wrappers — all names [C] from aob_native_strings
    def read_block(self, address: int, size: int) -> bytes:   return self.read(address, size)
    def read_bytes(self, address: int, size: int) -> bytes:   return self.read(address, size)

    def read_ptr64(self, address: int) -> int:  # [C]
        return struct.unpack('<Q', self.read(address, 8))[0]

    def read_ascii_z(self, address: int, max_len: int = 256) -> str:  # [C]
        data = self.read(address, max_len)
        end = data.find(b'\x00')
        raw = data[:end] if end >= 0 else data
        return raw.decode('ascii', errors='replace')

    # Typed scalar readers — all names [C]
    def read_u8(self,  addr: int) -> int:   return struct.unpack('<B', self.read(addr, 1))[0]
    def read_u16(self, addr: int) -> int:   return struct.unpack('<H', self.read(addr, 2))[0]
    def read_u32(self, addr: int) -> int:   return struct.unpack('<I', self.read(addr, 4))[0]
    def read_u64(self, addr: int) -> int:   return struct.unpack('<Q', self.read(addr, 8))[0]
    def read_i32(self, addr: int) -> int:   return struct.unpack('<i', self.read(addr, 4))[0]
    def read_i64(self, addr: int) -> int:   return struct.unpack('<q', self.read(addr, 8))[0]
    def read_f32(self, addr: int) -> float: return struct.unpack('<f', self.read(addr, 4))[0]
    def read_f64(self, addr: int) -> float: return struct.unpack('<d', self.read(addr, 8))[0]
