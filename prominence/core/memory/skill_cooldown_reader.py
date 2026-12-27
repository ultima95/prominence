# module: prominence.core.memory.skill_cooldown_reader
# RE source: runtime.dll, module init VA 0x181e41080
# Confidence: [C] all function names confirmed; used by skill_cooldown.engine._tick/_apply [C]
from __future__ import annotations


def cd_chain(session: object, skill_node_addr: int) -> int | None:  # line 13 [C]
    # Navigate to cooldown chain for a skill node [I]
    ...


def cd_address(session: object, gear_key: str, skill_name: str) -> int | None:  # line 17 [C]
    # Resolve cooldown field address for named skill [I]
    ...


def read_cd_ms(session: object, addr: int) -> float | None:  # line 30 [C]
    # Read cooldown milliseconds from address [I]
    try:
        return session.memory.reader.read_f64(addr)  # [I]
    except Exception:
        return None


def resolve_and_read(session: object, gear_key: str, skill_name: str) -> float | None:  # line 39 [C]
    # Combined: resolve address then read cooldown ms [I]
    # Called by skill_cooldown.engine._tick [C]
    addr = cd_address(session, gear_key, skill_name)
    if addr is None:
        return None
    return read_cd_ms(session, addr)
