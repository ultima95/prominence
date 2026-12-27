from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from prominence.core.ct.builtin_entries import CheatEntry
    from prominence.core.services.write_service import WriteService

from prominence.core.ct.types import ValueType  # [C] defined in ct.types
from prominence.core.memory import resolver as _resolver

_log = logging.getLogger(__name__)


def resolve_address(session, pov_desc, entry: CheatEntry):  # line 9
    try:
        return _resolver.resolve_address(session, entry)
    except Exception as exc:
        _log.warning("pov_write: could not resolve POV address")
        return None


def write_value(session, pov_desc, entry: CheatEntry, value: float, writes: WriteService) -> None:
    addr = resolve_address(session, pov_desc, entry)
    if addr is None:
        _log.warning("pov_write: could not resolve POV address")
        return
    if getattr(pov_desc, 'variable_type', None) == ValueType.FLOAT:
        writes.write_f32(addr, float(value))
    else:
        writes.write_i32(addr, int(value))
    _log.debug("pov_write: wrote POV=%.1f at 0x%X", value, addr)
