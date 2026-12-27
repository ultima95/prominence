# module: prominence.core.memory.driver_service
# RE source: runtime.dll string pool at 0x4d46d10, 0x4d46403
# Confidence: [C] string literals, service/device names, SCM API names, error messages; [I] method bodies, IOCTL details
from __future__ import annotations

import ctypes
import ctypes.wintypes
import logging
from pathlib import Path

_log = logging.getLogger(__name__)

DRIVER_NAME = 'ProminenceRead'       # [C]
DRIVER_SYS  = 'ProminenceRead.sys'  # [C]
DEVICE_PATH = r'\\.\ProminenceRead' # [C]

# SCM access flags [I] exact values; standard Windows constants
SC_MANAGER_ALL_ACCESS = 0xF003F
SERVICE_ALL_ACCESS    = 0xF01FF
SERVICE_KERNEL_DRIVER = 0x00000001
SERVICE_DEMAND_START  = 0x00000003
SERVICE_ERROR_NORMAL  = 0x00000001
SERVICE_CONTROL_STOP  = 0x00000001
ERROR_SERVICE_ALREADY_RUNNING = 1056


class DriverNotReadyError(RuntimeError):  # [I] class name
    pass


class DriverNotElevated(DriverNotReadyError):  # [I]
    pass


def _find_sys(exe_path: Path) -> Path | None:  # [I] body; path tokens [C/S]
    # Searches exe_path/parents → tools → driver → out → ProminenceRead.sys [C/S]
    for base in [exe_path.parent, *exe_path.parents]:
        for candidate in (
            base / 'tools' / 'driver' / 'out' / DRIVER_SYS,
            base / 'tools' / 'driver' / DRIVER_SYS,
        ):
            if candidate.is_file():
                return candidate
    return None


_INVALID_HANDLE = ctypes.c_void_p(-1).value  # 0xFFFFFFFFFFFFFFFF on 64-bit


def _handshake() -> bool:  # [I]
    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    k32.CreateFileW.restype = ctypes.c_void_p  # must be void_p to get 64-bit handle
    try:
        h = k32.CreateFileW(DEVICE_PATH, 0xC0000000, 0, None, 3, 0, None)
        if h is None or h == _INVALID_HANDLE:
            return False
        k32.CloseHandle(ctypes.c_void_p(h))
        return True
    except OSError:
        return False


def ensure_ready(exe_path: Path) -> str:  # [C] name; body [I]; returns device path string
    """Installs and starts ProminenceRead.sys kernel driver service."""
    _advapi = ctypes.WinDLL('advapi32', use_last_error=True)
    _advapi.OpenSCManagerW.restype = ctypes.c_void_p
    _advapi.OpenServiceW.restype = ctypes.c_void_p
    _advapi.CreateServiceW.restype = ctypes.c_void_p
    _shell32 = ctypes.WinDLL('shell32', use_last_error=True)

    if not _shell32.IsUserAnAdmin():
        raise DriverNotElevated('Driver service not ready: not elevated')  # [C]

    sys_path = _find_sys(exe_path)
    if sys_path is None:
        raise DriverNotReadyError('Driver service not ready: .sys not found')  # [C]

    hscm = _advapi.OpenSCManagerW(None, None, SC_MANAGER_ALL_ACCESS)
    if not hscm or hscm == _INVALID_HANDLE:
        raise DriverNotReadyError('Driver service not ready: install failed')  # [C]
    try:
        hsvc = _advapi.OpenServiceW(hscm, DRIVER_NAME, SERVICE_ALL_ACCESS)
        if not hsvc or hsvc == _INVALID_HANDLE:
            hsvc = _advapi.CreateServiceW(
                hscm, DRIVER_NAME, DRIVER_NAME,
                SERVICE_ALL_ACCESS, SERVICE_KERNEL_DRIVER,
                SERVICE_DEMAND_START, SERVICE_ERROR_NORMAL,
                str(sys_path), None, None, None, None, None,
            )
            if not hsvc or hsvc == _INVALID_HANDLE:
                raise DriverNotReadyError('Driver service not ready: install failed')  # [C]
        try:
            ok = _advapi.StartServiceW(hsvc, 0, None)
            if not ok and ctypes.get_last_error() != ERROR_SERVICE_ALREADY_RUNNING:
                raise DriverNotReadyError('Driver service not ready: start failed')  # [C]
            if not _handshake():
                raise DriverNotReadyError('Driver service not ready: handshake failed')  # [C]
        finally:
            _advapi.CloseServiceHandle(hsvc)
    finally:
        _advapi.CloseServiceHandle(hscm)

    return DEVICE_PATH


def shutdown() -> None:  # [C] name; body [I]
    _advapi = ctypes.WinDLL('advapi32', use_last_error=True)
    hscm = _advapi.OpenSCManagerW(None, None, SC_MANAGER_ALL_ACCESS)
    if not hscm:
        return
    try:
        hsvc = _advapi.OpenServiceW(hscm, DRIVER_NAME, SERVICE_ALL_ACCESS)
        if hsvc:
            try:
                buf = (ctypes.c_uint32 * 7)()
                _advapi.ControlService(hsvc, SERVICE_CONTROL_STOP, buf)
            finally:
                _advapi.CloseServiceHandle(hsvc)
    finally:
        _advapi.CloseServiceHandle(hscm)
