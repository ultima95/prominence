from __future__ import annotations

import logging
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from prominence.core.services.write_service import WriteService

_log = logging.getLogger(__name__)

OFF: float = 0.0  # [I] sentinel for "disabled"
MAX_TARGET_MS: float = 30000.0  # [I] from config lookup
TOLERANCE_MS: float = 1.0  # [I]


class SkillCooldownEngine:  # line 19

    def __init__(self) -> None:
        self._write: Optional[WriteService] = None

    def set_write_service(self, ws: WriteService) -> None:  # line 25
        self._write = ws

    def tick(self, session) -> None:  # line 28
        try:
            self._tick(session)
        except Exception as exc:
            _log.warning("skill_cooldown: tick error: %s", exc)

    def _tick(self, session) -> None:  # line 36; body 0x1815a8180 [C]
        if self._write is None:
            return
        # read attached session / skill node target state [I]
        try:
            skills = self._get_skill_targets(session)
        except Exception as exc:
            _log.warning("skill_cooldown: could not read skill nodes: %s", exc)
            return
        for skill, target_ms in skills:
            clamped = min(max(target_ms, OFF), MAX_TARGET_MS)
            if clamped == OFF:
                continue
            self._apply(session, skill, clamped)

    def _apply(self, session, skill, target_ms: float) -> None:  # line 65; body 0x1815aa980 [C]
        if self._write is None:
            return
        address = self._resolve_cd_address(session, skill)
        if address is None:
            return
        current_ms = self._read_cd(session, address)
        if current_ms is None:
            return
        if abs(current_ms - target_ms) < TOLERANCE_MS:
            return
        self._write.write_f64(address, target_ms)
        _log.debug("skill cooldown: %s %.0f -> %.0f ms", self._skill_name(skill), current_ms, target_ms)

    def _get_skill_targets(self, session) -> list[tuple]:  # [I]
        # [I] reconstructed from constant blob
        addresses = getattr(session, 'skill_node_addresses', {})
        if callable(addresses):
            addresses = addresses()
        catalog = getattr(getattr(session, 'profile', None), 'catalog', None)
        if catalog is None:
            catalog = getattr(session, 'catalog', {})
        result = []
        for skill, node in (addresses or {}).items():
            offered = getattr(catalog, 'is_offered', None)
            if callable(offered):
                try:
                    if not offered(skill):
                        continue
                except Exception:
                    continue
            target = getattr(self, '_targets', {}).get(skill, None)
            if target is None:
                target = getattr(self, skill, None)
            if target is not None:
                try:
                    result.append((skill, float(target)))
                except (TypeError, ValueError):
                    pass
        return result

    def _resolve_cd_address(self, session, skill) -> Optional[int]:  # [I]
        # [I] reconstructed from constant blob
        reader = getattr(session, 'skill_cooldown_reader', None)
        if reader is None:
            try:
                from prominence.core.memory import skill_cooldown_reader as reader
            except Exception:
                _log.debug("skill_cooldown: reader unavailable")
                return None
        nodes = getattr(session, 'skill_node_addresses', {})
        if callable(nodes):
            nodes = nodes()
        node = (nodes or {}).get(skill)
        chain = getattr(reader, 'cd_chain', None)
        if node is not None and callable(chain):
            try:
                address = chain(session, node)
                if address:
                    return address
            except Exception:
                pass
        resolve = getattr(reader, 'cd_address', None)
        if callable(resolve):
            try:
                return resolve(session, getattr(session, '_gear', None) or getattr(session, 'current_gear', ''), self._skill_name(skill))
            except Exception:
                _log.debug("skill_cooldown: address resolve failed", exc_info=True)
        return None

    def _read_cd(self, session, address: int) -> Optional[float]:  # [I]
        # [I] reconstructed from constant blob
        reader = getattr(session, '_reader', None)
        if reader is None:
            memory = getattr(session, 'memory', None)
            reader = getattr(memory, 'reader', None)
        try:
            return float(reader.read_f64(address)) if reader is not None else None
        except Exception:
            _log.debug("skill_cooldown: cooldown read failed", exc_info=True)
            return None

    def _skill_name(self, skill) -> str:  # [I]
        # [I] reconstructed from constant blob
        return str(getattr(skill, 'name', skill))
