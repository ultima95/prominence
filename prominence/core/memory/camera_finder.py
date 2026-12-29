# module: prominence.core.memory.camera_finder
# Finds the live CCamera object by its class name, so no game_main or GamePack is needed.
# Read-only. Not from the original binary; same method as tools/zoom.py, which works on
# the live client.
#
# The 64-bit client carries MSVC class names (RTTI):
#   class name -> type descriptor -> object locator -> vtable -> object on the heap
# The exe keeps a global pointer to the camera, so its own writable data is checked first (fast);
# all of the game's memory is searched only if that gives no clear answer.
from __future__ import annotations

import ctypes
import struct
import subprocess
from array import array
from typing import Callable, Iterator, NamedTuple

from prominence.core.memory import camera_math

CLASS_NAME = b".?AVCCamera@@\0"
_AC_SERVICES = ("EasyAntiCheat", "EasyAntiCheat_EOS", "BEService", "xhunter1", "vgc")
_CHUNK = 4 << 20
_NOT_YET = "No camera yet. Go into the game; the login screen has none."


class CameraNotFound(Exception):
    """The search finished without one usable camera. The message is shown to the user."""


class AntiCheatActive(CameraNotFound):
    """An anti-cheat service is running, so nothing is searched and no other way is tried."""


class Found(NamedTuple):
    address: int
    vtables: frozenset      # first 8 bytes of a live camera are one of these
    how: str                # for the diagnostics window


def _find_all(blob: bytes, pattern: bytes, align: int = 1) -> Iterator[int]:
    at = blob.find(pattern)
    while at >= 0:
        if at % align == 0:
            yield at
        at = blob.find(pattern, at + 1)


def find_vtables(image: bytes, base: int) -> frozenset:
    """Primary vtable addresses of CCamera in a mapped x64 image."""
    out = set()
    for name_at in _find_all(image, CLASS_NAME):
        for hit in _find_all(image, struct.pack('<I', name_at - 16), 4):
            col = hit - 12
            if col < 0 or col + 24 > len(image):
                continue
            signature, offset = struct.unpack_from('<2I', image, col)
            own_rva = struct.unpack_from('<I', image, col + 20)[0]
            if (signature, offset, own_rva) == (1, 0, col):     # x64, primary base
                out.update(base + p + 8 for p in _find_all(image, struct.pack('<Q', base + col), 8))
    return frozenset(out)


def _from_globals(mem, base: int, size: int, vtables: frozenset) -> set:
    """Cameras that the exe's own global variables point to."""
    pointers = set()
    for start, length in mem.global_regions(base, size):
        for off in range(0, length, _CHUNK):
            values = array('Q', mem.read(start + off, min(_CHUNK, length - off) // 8 * 8))
            pointers.update(v for v in values if 0x10000 <= v < 0x7FFFFFFF0000 and not v & 7)
    return {p for p in pointers if not base <= p < base + size and _is_camera(mem, p, vtables)}


def _is_camera(mem, addr: int, vtables: frozenset) -> bool:
    return (struct.unpack('<Q', mem.read(addr, 8))[0] in vtables
            and camera_math.parse_lens(mem.read(addr, camera_math.BLOB_SIZE)) is not None)


def search(mem, stopped: Callable[[], bool] = lambda: False, thorough: bool = True) -> Found:
    """Find the one usable camera. thorough=False checks only the exe's global variables.

    mem needs module(), global_regions(base, size), heap_regions() and read(addr, size).
    """
    base, size = mem.module()
    image = b"".join(mem.read(base + o, min(_CHUNK, size - o)) for o in range(0, size, _CHUNK))
    vtables = find_vtables(image, base)
    if not vtables:
        raise CameraNotFound("This client has no camera class name to search for.")
    usable = _from_globals(mem, base, size, vtables)
    if len(usable) == 1:
        return Found(usable.pop(), vtables, "pointer in the exe")
    if not thorough:
        raise CameraNotFound(_NOT_YET)

    patterns = [struct.pack('<Q', v) for v in vtables]
    usable = set()
    for start, length in mem.heap_regions():
        for off in range(0, length, _CHUNK):
            if stopped():
                raise CameraNotFound("Search stopped.")
            blob = mem.read(start + off, min(_CHUNK, length - off))
            for pattern in patterns:
                usable.update(a for a in (start + off + i for i in _find_all(blob, pattern, 8))
                              if _is_camera(mem, a, vtables))
    if not usable:
        raise CameraNotFound(_NOT_YET)
    if len(usable) > 1:
        raise CameraNotFound(f"Found {len(usable)} cameras and cannot tell which one is in use.")
    return Found(usable.pop(), vtables, "full memory search")


def find(pid: int, stopped: Callable[[], bool] = lambda: False, thorough: bool = True) -> Found:
    """Search a running game. Can take seconds: call it off the UI thread. Windows only."""
    for name in _AC_SERVICES:
        query = subprocess.run(['sc', 'query', name], capture_output=True, text=True, errors='replace',
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if 'RUNNING' in query.stdout:
            raise AntiCheatActive(f"Off, because the anti-cheat service {name} is running.")
    mem = _ProcessMemory(pid)
    try:
        return search(mem, stopped, thorough)
    finally:
        mem.close()


class _ProcessMemory:
    """Bulk reads over its own handle, so detaching mid-search cannot pull it away."""

    def __init__(self, pid: int) -> None:
        from ctypes import wintypes as w

        class Region(ctypes.Structure):
            _fields_ = [('base', ctypes.c_uint64), ('alloc', ctypes.c_uint64), ('alloc_protect', w.DWORD),
                        ('pad1', w.DWORD), ('size', ctypes.c_uint64), ('state', w.DWORD),
                        ('protect', w.DWORD), ('type', w.DWORD), ('pad2', w.DWORD)]

        self._Region = Region
        self._k = k = ctypes.WinDLL('kernel32', use_last_error=True)
        self._ps = ps = ctypes.WinDLL('psapi', use_last_error=True)
        k.OpenProcess.restype = w.HANDLE
        k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        k.CloseHandle.argtypes = [w.HANDLE]
        k.ReadProcessMemory.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                        ctypes.POINTER(ctypes.c_size_t)]
        k.VirtualQueryEx.restype = ctypes.c_size_t
        k.VirtualQueryEx.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.POINTER(Region), ctypes.c_size_t]
        ps.EnumProcessModulesEx.argtypes = [w.HANDLE, ctypes.POINTER(ctypes.c_void_p), w.DWORD,
                                            ctypes.POINTER(w.DWORD), w.DWORD]
        self._handle = k.OpenProcess(0x0010 | 0x0400, False, pid)   # VM_READ | QUERY_INFORMATION
        if not self._handle:
            raise CameraNotFound(f"Windows denied read access (error {ctypes.get_last_error()}). Try running this app as administrator.")

    def close(self) -> None:
        self._k.CloseHandle(self._handle)

    def _raw(self, addr: int, size: int):
        buf, got = ctypes.create_string_buffer(size), ctypes.c_size_t(0)
        self._k.ReadProcessMemory(self._handle, addr, buf, size, ctypes.byref(got))
        return buf.raw if got.value == size else None

    def read(self, addr: int, size: int) -> bytes:
        whole = self._raw(addr, size)
        if whole is not None:
            return whole
        out, end = [], addr + size          # unreadable pages come back as zeros
        while addr < end:
            n = min(0x1000 - addr % 0x1000, end - addr)
            out.append(self._raw(addr, n) or bytes(n))
            addr += n
        return b"".join(out)

    def module(self) -> tuple[int, int]:
        """(base, size) of the game's exe."""
        from ctypes import wintypes as w
        mod, need = ctypes.c_void_p(), w.DWORD()
        if not self._ps.EnumProcessModulesEx(self._handle, ctypes.byref(mod), ctypes.sizeof(mod),
                                             ctypes.byref(need), 3) or not mod.value:
            raise CameraNotFound(f"Cannot list the game's modules (error {ctypes.get_last_error()}).")
        head = self.read(mod.value, 0x1000)
        pe = struct.unpack_from('<I', head, 0x3C)[0]
        if pe > 0xF00 or struct.unpack_from('<H', head, pe + 24)[0] != 0x20B:
            raise CameraNotFound("The camera search only supports the 64-bit client.")
        return mod.value, struct.unpack_from('<I', head, pe + 24 + 56)[0]

    def _regions(self, addr: int, end: int) -> Iterator:
        m = self._Region()
        while addr < end and self._k.VirtualQueryEx(self._handle, addr, ctypes.byref(m), ctypes.sizeof(m)):
            if m.state == 0x1000:       # committed
                yield m
            addr = m.base + m.size

    def heap_regions(self) -> Iterator[tuple[int, int]]:
        for m in self._regions(0x10000, 0x7FFFFFFF0000):
            if m.type == 0x20000 and m.protect == 0x04:         # private, read/write
                yield m.base, m.size

    def global_regions(self, base: int, size: int) -> Iterator[tuple[int, int]]:
        for m in self._regions(base, base + size):
            if m.protect in (0x04, 0x08, 0x40, 0x80):           # writable, incl. copy-on-write
                yield m.base, min(m.size, base + size - m.base)
