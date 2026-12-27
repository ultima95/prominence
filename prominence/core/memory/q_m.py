# module: prominence.core.memory.q_m
# RE source: runtime.dll, module init VA 0x181da94c0
# Confidence: function names/lines [C]; SCM service names/detection logic [I]
from __future__ import annotations

import ctypes
import ctypes.wintypes
import logging

_log = logging.getLogger(__name__)

UNAVAILABLE = 'unavailable'  # [I] sentinel value

_SC_MANAGER_CONNECT    = 0x0001
_SERVICE_QUERY_STATUS  = 0x0004
_SERVICE_RUNNING       = 0x00000004

_advapi32 = ctypes.WinDLL('advapi32', use_last_error=True)  # [I]

_warned: set[str] = set()

# [I] Anti-cheat service names not recovered; placeholders only.
_AC_SERVICE_NAMES: tuple[str, ...] = ()


class _SERVICE_STATUS(ctypes.Structure):  # [I]
    _fields_ = [
        ('dwServiceType',             ctypes.wintypes.DWORD),
        ('dwCurrentState',            ctypes.wintypes.DWORD),
        ('dwControlsAccepted',        ctypes.wintypes.DWORD),
        ('dwWin32ExitCode',           ctypes.wintypes.DWORD),
        ('dwServiceSpecificExitCode', ctypes.wintypes.DWORD),
        ('dwCheckPoint',              ctypes.wintypes.DWORD),
        ('dwWaitHint',                ctypes.wintypes.DWORD),
    ]


def _warn_once(msg: str) -> None:  # line 32 [C]
    if msg not in _warned:
        _warned.add(msg)
        _log.warning(msg)


def _state() -> int | None:  # line 38 [C]
    # Queries Windows SCM for known anti-cheat service running state. [I] logic
    try:
        sc_mgr = _advapi32.OpenSCManagerW(None, None, _SC_MANAGER_CONNECT)
        if not sc_mgr:
            return None
        try:
            for name in _AC_SERVICE_NAMES:
                svc = _advapi32.OpenServiceW(sc_mgr, name, _SERVICE_QUERY_STATUS)
                if not svc:
                    continue
                try:
                    status = _SERVICE_STATUS()
                    if _advapi32.QueryServiceStatus(svc, ctypes.byref(status)):
                        return status.dwCurrentState
                finally:
                    _advapi32.CloseServiceHandle(svc)
        finally:
            _advapi32.CloseServiceHandle(sc_mgr)
    except OSError:
        pass
    return None


def running() -> bool:  # line 56 [C]
    state = _state()
    return state == _SERVICE_RUNNING


def refusal_message() -> str:  # line 74 [C]
    # Returns localised refusal message; i18n module [I].
    return UNAVAILABLE
