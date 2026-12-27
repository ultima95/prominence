# module: prominence.core.memory.resolver
# RE source: runtime.dll, module init VA 0x181e22680
# Confidence: [C] all function names, error class names, constant/tag names confirmed; bodies [I]
from __future__ import annotations

import ctypes
import logging
import time
from typing import Optional, Protocol

from prominence.core.ct.types import CheatEntry, ValueType

_log = logging.getLogger(__name__)


class ResolveError(Exception):   # [C]
    pass


class NullPointerError(ResolveError):  # [C]
    pass


# Rate-limiting state for resolve failure logs [I]
_RESOLVE_LOG_INTERVAL_S: float = 30.0  # [I] exact value
_last_log_time: dict[int, float] = {}

# Entry kind tags [C]
_A      = '_A'
_B      = '_B'
_C      = '_C'
_D      = '_D'
_E      = '_E'
_NATIVE = '_NATIVE'
_READS  = '_READS'
ANCHOR  = 'ANCHOR'

_LAST_HOP_FROM_CODE: dict[str, int] = {}  # [I] cached last-hop offsets


class SessionLike(Protocol):  # line 27 [C]
    # Protocol for session objects that expose a memory reader [I]
    @property
    def memory(self) -> object: ...  # [I]


def _should_log_resolve_failure(entry: object) -> bool:  # line 19 [C]
    now = time.monotonic()
    if now - _last_log_time.get(id(entry), 0.0) >= _RESOLVE_LOG_INTERVAL_S:
        _last_log_time[id(entry)] = now
        return True
    return False


def _entry_gear(entry: object, session: object) -> str | None:  # line 33 [C]
    return getattr(session, '_gear', None)


def resolve_address(session: object, entry: object) -> int | None:  # line 45 [C]
    bases = getattr(session, '_bases', {})
    expr = getattr(entry, 'expr', entry)
    base_or_zero = 0
    if hasattr(expr, 'is_module_relative') and expr.is_module_relative():
        module_base = getattr(expr, 'module_base', None)
        base_or_zero = bases.get(module_base)
        if base_or_zero is None:
            if _should_log_resolve_failure(entry):
                _log.debug('resolve_address: module_base %r not in bases for %r', module_base, entry)
            return None
    addr = base_or_zero + getattr(expr, 'offset', 0)
    if hasattr(entry, 'has_pointer_chain') and entry.has_pointer_chain():
        try:
            addr = session._reader.read_ptr64(addr) + getattr(expr, 'final_offset', 0)
        except Exception:
            if _should_log_resolve_failure(entry):
                _log.debug('resolve_address: pointer chain read failed for %r', entry)
            return None
    if addr == 0:
        if _should_log_resolve_failure(entry):
            _log.debug('resolve_address: resolved to null for %r', entry)
        return None
    return addr


def _last_hop(entry: object, addr: int) -> int:  # line 76 [C]
    return addr + getattr(entry, 'final_offset', 0)


def _native_row(session: object, entry: object) -> object | None:  # line 82 [C]
    return None


def read_all(session: object, entries: list) -> dict:  # line 96 [C]
    return {id(e): _read_quietly(session, e) for e in entries}


def _read_quietly(session: object, entry: object) -> object | None:  # line 126 [C]
    try:
        return read_value(session, entry)
    except Exception:
        return None


def read_value(session: object, entry: object) -> object:  # line 133 [C]
    addr = resolve_address(session, entry)
    return _dispatch(session, entry, addr) if addr else None


def _dispatch(session: object, entry: object, addr: int) -> object:  # line 174 [C]
    reader = getattr(session, '_reader', None)
    vt = getattr(entry, 'value_type', None)
    if reader is None:
        return None
    if vt == ValueType.FLOAT:
        return reader.read_f32(addr)
    if vt == ValueType.DOUBLE:
        return reader.read_f64(addr)
    if vt in (ValueType.INT32, ValueType.DWORD):
        return reader.read_i32(addr)
    if vt == ValueType.QWORD:
        return reader.read_u64(addr)
    if vt == ValueType.INT64:
        if hasattr(reader, 'read_i64'):
            return reader.read_i64(addr)
        return ctypes.c_int64(reader.read_u64(addr)).value
    if vt == ValueType.WORD:
        return reader.read_u16(addr)
    if vt == ValueType.BYTE:
        return reader.read_u8(addr)
    if vt == ValueType.POINTER:
        return reader.read_ptr64(addr)
    return None
