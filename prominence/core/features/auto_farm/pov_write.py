from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from prominence.core.ct.builtin_entries import CheatEntry
    from prominence.core.services.write_service import WriteService

from prominence.core.ct.types import ValueType  # [C] defined in ct.types

_log = logging.getLogger(__name__)


def resolve_address(session, pov_desc, entry: CheatEntry):  # line 9
    try:
        return session.memory.resolver.resolve_address(entry)
    except Exception as exc:
        _log.warning("pov_write: could not resolve POV address")
        return None


def write_value(session, pov_desc, value: float, writes: WriteService) -> None:  # line 20
    address = resolve_address(session, pov_desc, pov_desc.entry)
    if address is None:
        return
    try:
        if pov_desc.variable_type == ValueType.FLOAT:
            writes.write_f32(address, value)
        else:
            writes.write_i32(address, int(value))
        _log.debug("pov_write: wrote POV=%.1f at 0x%X", value, address)
    except Exception as exc:
        _log.warning("pov_write: write failed at 0x%X: %s", address, exc)
