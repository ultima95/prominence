from __future__ import annotations

import logging
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from prominence.core.services.write_service import WriteService

_log = logging.getLogger(__name__)

MIN_BONUS_DEG: float = 0.5
MAX_BONUS_DEG: float = 10800.0
_EPSILON_DEG: float = 0.05
_MAX_WRITES_PER_TICK: int = 24
_BACKOFF_TICKS_MAX: int = 64


class MissileTurnRateEngine:  # line 19

    def __init__(self) -> None:
        self._write: Optional[WriteService] = None
        self._steered: float = 0.0
        self._last_total: float = 0.0
        self._running: bool = False
        self._backoff: int = 0

    def set_write_service(self, ws: WriteService) -> None:  # line 32
        self._write = ws

    def stop(self) -> None:  # line 38
        self._running = False
        self._steered = 0.0
        self._last_total = 0.0
        self._backoff = 0

    def wants_fast_tick(self) -> bool:  # line 45
        return self._running and self._write is not None

    @property
    def steered(self) -> float:  # line 49
        return self._steered

    @property
    def last_total_deg(self) -> float:  # line 53
        return self._last_total

    def tick(self, session) -> None:  # line 56
        try:
            self._tick(session)
        except Exception as exc:
            _log.warning("missile_turn_rate: tick error: %s", exc)

    def _tick(self, session) -> None:  # line 63
        if self._write is None:
            return
        # [I] iterate over active projectiles and steer each
        projectiles = self._get_projectiles(session)
        writes_this_tick = 0
        for proj in projectiles:
            if writes_this_tick >= _MAX_WRITES_PER_TICK:
                break
            if self._backoff > 0:
                self._backoff -= 1
                continue
            self._steer(session, proj)
            writes_this_tick += 1

    def _steer(self, session, proj) -> None:
        """Write the effective turn rate bonus to the projectile's turn_rate_site."""
        # [I] reconstructed from constant blob
        bonus = min(self._effective_bonus(), MAX_BONUS_DEG)
        if abs(bonus - getattr(self, '_last_total', 0.0)) < _EPSILON_DEG:
            return
        # address resolution via session resolver
        addr = self._get_turn_rate_site(proj)
        if addr is None:
            return
        try:
            self._write.write_f32(addr, bonus)
            self._last_total = bonus
            self._steered = True
        except Exception as exc:
            _log.warning("missile_turn_rate: write failed: %s", exc)

    def _get_projectiles(self, session) -> list:  # [I]
        # [I] reconstructed from constant blob
        source = getattr(session, 'projectile_reader', None)
        if source is None:
            source = getattr(session, '_projectile_reader', None)
        if source is None:
            try:
                from prominence.core.memory import projectile_reader as source
            except Exception:
                _log.debug("missile_turn_rate: projectile_reader unavailable")
                return []
        read = getattr(source, 'read_projectiles', None)
        if read is None:
            read = getattr(source, 'projectiles', None)
        if not callable(read):
            return []
        try:
            projectiles = read(session)
        except TypeError:
            try:
                projectiles = read(getattr(session, '_reader', None), session)
            except Exception:
                _log.debug("missile_turn_rate: projectile read failed", exc_info=True)
                return []
        except Exception:
            _log.debug("missile_turn_rate: projectile read failed", exc_info=True)
            return []
        result = []
        for proj in projectiles or ():
            owned = getattr(source, 'owned_by_us', None)
            steerable = getattr(source, 'is_steerable_missile', None)
            supported = getattr(source, 'supports_turn_rate', None)
            try:
                if callable(owned) and not owned(session, proj):
                    continue
                if callable(steerable) and not steerable(proj):
                    continue
                if callable(supported) and not supported(proj):
                    continue
            except Exception:
                continue
            result.append(proj)
        return result

    def _get_turn_rate_site(self, proj) -> Optional[int]:  # [I]
        # [I] reconstructed from constant blob
        site = getattr(proj, 'turn_rate_site', None)
        if callable(site):
            try:
                site = site()
            except Exception:
                return None
        if site is None:
            site = getattr(proj, 'turn_rate_address', None)
        return site if isinstance(site, int) and site else None

    def _base_rate(self) -> float:  # line 121
        # [I] reconstructed from constant blob
        value = getattr(self, '_base_turn_rate', None)
        if value is not None:
            try:
                return float(value)
            except (TypeError, ValueError):
                pass
        bases = getattr(self, '_base_by_template', {})
        template = getattr(self, '_active_template', None)
        try:
            return float(bases.get(template, 0.0))
        except (AttributeError, TypeError, ValueError):
            return 0.0

    def _asked_bonus(self) -> float:  # line 139
        # [I] reconstructed from constant blob
        try:
            return float(getattr(self, '_bonus_deg', MIN_BONUS_DEG))
        except (TypeError, ValueError):
            return MIN_BONUS_DEG

    def _cap(self) -> float:  # line 148
        # [I] reconstructed from constant blob
        try:
            return float(getattr(self, '_max_total', MAX_BONUS_DEG))
        except (TypeError, ValueError):
            return MAX_BONUS_DEG

    def _effective_bonus(self) -> float:  # line 156
        # [I] reconstructed from constant blob
        asked = self._asked_bonus()
        cap = self._cap()
        return max(MIN_BONUS_DEG, min(asked, cap))
