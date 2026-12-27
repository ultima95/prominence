# module: prominence.core.memory.resolver
# RE source: runtime.dll, module init VA 0x181e22680
# Confidence: [C] all function names, error class names, constant/tag names confirmed; bodies [I]
from __future__ import annotations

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
_last_log_time: dict[str, float] = {}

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
    # Rate-limits resolve failure logging to once per _RESOLVE_LOG_INTERVAL_S [I]
    key = getattr(entry, 'key', repr(entry))
    now = time.monotonic()
    if now - _last_log_time.get(key, 0.0) >= _RESOLVE_LOG_INTERVAL_S:
        _last_log_time[key] = now
        return True
    return False


def _entry_gear(entry: object, session: object) -> str | None:  # line 33 [C]
    # Returns the active gear slot for entry in session [I]
    return None  # [I]


def resolve_address(session: object, entry: object) -> int | None:  # line 45 [C]
    # Main address resolution entry point.
    # Resolves an AddressExpr/CheatEntry to a concrete game memory address.
    # Follows pointer chain, handles ANCHOR/module-relative. [C description]
    # Returns None on failure (and logs if _should_log_resolve_failure). [C]
    try:
        return _resolve(session, entry)
    except (ResolveError, NullPointerError):
        if _should_log_resolve_failure(entry):
            _log.debug('resolve_address failed for %r', entry)
        return None
    except Exception:
        return None


def _resolve(session: object, entry: object) -> int | None:  # [I] internal
    expr = getattr(entry, 'expr', None)
    if expr is None:
        return None
    reader = getattr(getattr(session, 'memory', None), 'reader', None)
    if reader is None:
        return None
    # [I] actual resolution logic depends on expr.base, offsets, module fields
    return None


def _last_hop(entry: object, addr: int) -> int:  # line 76 [C]
    # Applies the last pointer dereference in a chain [I]
    return addr  # [I]


def _native_row(session: object, entry: object) -> object | None:  # line 82 [C]
    # Looks up native row for an entry from session memory reader [I]
    return None  # [I]


def read_all(session: object, entries: list) -> dict:  # line 96 [C]
    # Resolves and reads all entries, returning {key: value} [I]
    result = {}
    for entry in entries:
        try:
            value = read_value(session, entry)
            result[getattr(entry, 'key', id(entry))] = value
        except Exception:
            pass
    return result


def _read_quietly(session: object, entry: object) -> object | None:  # line 126 [C]
    try:
        return read_value(session, entry)
    except Exception:
        return None


def read_value(session: object, entry: object) -> object:  # line 133 [C]
    # Resolves address then dispatches by entry.value_type [C]
    addr = resolve_address(session, entry)
    if addr is None:
        raise ResolveError(f'Could not resolve address for {entry!r}')
    return _dispatch(session, entry, addr)


def _dispatch(session: object, entry: object, addr: int) -> object:  # line 174 [C]
    # Type-based read dispatch [I] — reader calls inferred from ValueType
    reader = getattr(getattr(session, 'memory', None), 'reader', None)
    vt = getattr(entry, 'value_type', ValueType.UNKNOWN)
    if reader is None:
        raise ResolveError('No memory reader on session')
    if vt == ValueType.FLOAT:
        return reader.read_f32(addr)
    if vt == ValueType.DOUBLE:
        return reader.read_f64(addr)
    if vt in (ValueType.DWORD, ValueType.INT32):
        return reader.read_i32(addr)
    if vt in (ValueType.QWORD, ValueType.INT64):
        return reader.read_u64(addr)
    if vt == ValueType.POINTER:
        return reader.read_ptr64(addr)
    if vt == ValueType.BYTE:
        return reader.read_u8(addr)
    if vt == ValueType.WORD:
        return reader.read_u16(addr)
    raise ResolveError(f'Unsupported value type {vt}')  # [I]
