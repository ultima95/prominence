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
        bonus = min(self._effective_bonus(), MAX_BONUS_DEG)
        if abs(bonus - getattr(self, '_last_total', 0.0)) < _EPSILON_DEG:
            return
        # address resolution via session resolver
        addr = getattr(proj, 'turn_rate_site', None)
        if addr is None:
            return
        try:
            self._write.write_f32(addr, bonus)
            self._last_total = bonus
            self._steered = True
        except Exception as exc:
            _log.warning("missile_turn_rate: write failed: %s", exc)

    def _get_projectiles(self, session) -> list:  # [I]
        return []

    def _get_turn_rate_site(self, proj) -> Optional[int]:  # [I]
        return None

    def _base_rate(self) -> float:  # line 121
        return 0.0  # [I] read from projectile reader

    def _asked_bonus(self) -> float:  # line 139
        return getattr(self, '_bonus_deg', MIN_BONUS_DEG)  # [I] from config

    def _cap(self) -> float:  # line 148
        return MAX_BONUS_DEG

    def _effective_bonus(self) -> float:  # line 156
        asked = self._asked_bonus()
        cap = self._cap()
        return max(MIN_BONUS_DEG, min(asked, cap))
