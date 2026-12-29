from __future__ import annotations

import ctypes
import sys


class _Entry(ctypes.Structure):     # PROCESSENTRY32W; c_uint16 because wchar_t is 4 bytes off Windows
    _fields_ = [('dwSize', ctypes.c_uint32), ('cntUsage', ctypes.c_uint32), ('th32ProcessID', ctypes.c_uint32),
                ('th32DefaultHeapID', ctypes.c_size_t), ('th32ModuleID', ctypes.c_uint32),
                ('cntThreads', ctypes.c_uint32), ('th32ParentProcessID', ctypes.c_uint32),
                ('pcPriClassBase', ctypes.c_int32), ('dwFlags', ctypes.c_uint32), ('szExeFile', ctypes.c_uint16 * 260)]


def find_pids(process_name: str) -> list[int]:
    """PIDs of running processes with this exe name. Takes milliseconds, safe to poll."""
    if sys.platform != 'win32':
        return []
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    k.CreateToolhelp32Snapshot.argtypes = [ctypes.c_uint32, ctypes.c_uint32]
    for step in (k.Process32FirstW, k.Process32NextW):
        step.argtypes = [ctypes.c_void_p, ctypes.POINTER(_Entry)]
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    snapshot = k.CreateToolhelp32Snapshot(0x2, 0)       # TH32CS_SNAPPROCESS
    if snapshot in (None, ctypes.c_void_p(-1).value):
        raise OSError(f"cannot list processes (error {ctypes.get_last_error()})")
    try:
        entry, pids = _Entry(dwSize=ctypes.sizeof(_Entry)), []
        more = k.Process32FirstW(snapshot, ctypes.byref(entry))
        while more:
            name = bytes(entry.szExeFile).decode('utf-16-le', 'replace').split('\0', 1)[0]
            if name.lower() == process_name.lower():
                pids.append(entry.th32ProcessID)
            more = k.Process32NextW(snapshot, ctypes.byref(entry))
        return pids
    finally:
        k.CloseHandle(snapshot)
