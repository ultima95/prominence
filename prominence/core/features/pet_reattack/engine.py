from __future__ import annotations

import logging
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from prominence.core.services.write_service import WriteService

_log = logging.getLogger(__name__)

MIN_PCT: float = 1.0    # [I]
MAX_PCT: float = 99.0   # [I]
PET_SLOT: int = 0       # [I]
_ITEM_REFRESH_S: float = 0.5  # [I]


class PetReattackEngine:  # line 23

    def __init__(self) -> None:
        self._write: Optional[WriteService] = None
        self._calibrated: bool = False
        self._pet_name: Optional[str] = None
        self._pet_equipped: bool = False
        self._pet_unreadable: bool = False
        self._paused_for_new_pet: bool = False
        self._previous_pet_name: Optional[str] = None
        self._achieved_period: float = 0.0
        self._applied_percent: float = 0.0
        self._natural_period: float = 0.0
        self._is_on_flag: bool = False
        self._typed_percent_val: float = MIN_PCT
        self._floor: float = 0.0
        self._sweep_min: float = 0.0
        self._sweep_max: float = 0.0

    def set_write_service(self, ws: WriteService) -> None:  # line 36
        self._write = ws

    def stop(self) -> None:  # line 42
        self._is_on_flag = False
        self._calibrated = False

    def _stand_down(self) -> None:  # line 48
        self._calibrated = False
        self._sweep_min = 0.0
        self._sweep_max = 0.0

    def _reset_calibration(self) -> None:  # line 55
        self._calibrated = False
        self._achieved_period = 0.0

    @property
    def calibrated(self) -> bool:  # line 62
        return self._calibrated

    @property
    def pet_name(self) -> Optional[str]:  # line 66
        return self._pet_name

    @property
    def pet_equipped(self) -> bool:  # line 70
        return self._pet_equipped

    @property
    def pet_unreadable(self) -> bool:  # line 74
        return self._pet_unreadable

    @property
    def paused_for_new_pet(self) -> bool:  # line 78
        return self._paused_for_new_pet

    @property
    def previous_pet_name(self) -> Optional[str]:  # line 82
        return self._previous_pet_name

    def confirm_pet(self) -> None:  # line 85
        self._previous_pet_name = self._pet_name

    def refresh_pet_identity(self) -> None:  # line 88
        pass  # [I] reads from inventory/resolver

    def wants_fast_tick(self) -> bool:  # line 92
        return self._is_on_flag and self._write is not None

    @property
    def achieved_period(self) -> float:  # line 96
        return self._achieved_period

    @property
    def applied_percent(self) -> float:  # line 100
        return self._applied_percent

    @property
    def natural_period(self) -> float:  # line 104
        return self._natural_period

    def tick(self, session) -> None:  # line 107
        try:
            self._tick(session)
        except Exception as exc:
            _log.warning("pet_reattack: tick error: %s", exc)

    def _tick(self, session) -> None:  # line 115; body 0x1814ba960 [C]
        if self._write is None:
            return
        # resolve pet controller / binding [I]
        controller = self._get_controller(session)
        if controller is None:
            return
        # calibrate sweep span
        sweep_min, sweep_max = self._get_sweep_span(session, controller)
        if not self._calibrated and sweep_min is not None and sweep_max is not None:
            self._sweep_min = sweep_min
            self._sweep_max = sweep_max
            self._calibrated = True
            _log.debug(
                "pet re-attack: calibrated span %.4fs (%.4f..%.4f)",
                sweep_max - sweep_min,
                sweep_min,
                sweep_max,
            )
        # read clock and compute effective percent [C]
        address = self._clock_address(session)
        if address is None:
            return
        clock = self._read_clock(session)
        if clock is None:
            return
        effective = self._effective_percent()
        self._floor = self._compute_floor(effective)
        self._applied_percent = effective
        self._write.write_f64(address, self._floor)

    def _get_controller(self, session) -> Optional[object]:  # [I]
        # [I] reconstructed from constant blob
        binding = getattr(session, 'controller_binding', None)
        if binding is None:
            binding = getattr(session, 'pet_controller', None)
        if binding is None:
            return None
        controller = getattr(binding, 'controller', binding)
        if callable(controller):
            try:
                controller = controller(session)
            except TypeError:
                controller = controller()
            except Exception:
                return None
        return controller

    def _get_sweep_span(self, session, controller) -> tuple[Optional[float], Optional[float]]:  # [I]
        # [I] reconstructed from constant blob
        sweep = getattr(controller, '_floor_sweep', None)
        if sweep is None:
            sweep = getattr(controller, 'floor_sweep', None)
        if callable(sweep):
            try:
                sweep = sweep(session)
            except TypeError:
                sweep = sweep()
            except Exception:
                return (None, None)
        if isinstance(sweep, (tuple, list)) and len(sweep) >= 2:
            try:
                return float(sweep[0]), float(sweep[1])
            except (TypeError, ValueError):
                return (None, None)
        return (None, None)

    def _is_on(self) -> bool:  # line 149
        return self._is_on_flag

    def _typed_percent(self) -> float:  # line 154
        return self._typed_percent_val

    def _cap(self) -> float:  # line 163
        return MAX_PCT

    def _effective_percent(self) -> float:  # line 171
        return min(max(self._typed_percent(), MIN_PCT), self._cap())

    def _clock_address(self, session) -> Optional[int]:  # line 178
        # [I] reconstructed from constant blob
        source = getattr(session, 'observe_clock_address', None)
        if callable(source):
            try:
                source = source(session)
            except TypeError:
                source = source()
            except Exception:
                return None
        return source if isinstance(source, int) and source else None

    def _read_clock(self, session) -> Optional[float]:  # line 182
        # [I] reconstructed from constant blob
        address = self._clock_address(session)
        if address is None:
            return None
        reader = getattr(session, '_reader', None)
        if reader is None:
            reader = getattr(getattr(session, 'memory', None), 'reader', None)
        try:
            return float(reader.read_f64(address)) if reader is not None else None
        except Exception:
            _log.debug("pet_reattack: clock read failed", exc_info=True)
            return None

    def _apply_percent(self, session) -> None:  # line 192; body 0x1814c01f0 [C]
        # [I] reconstructed from constant blob
        # computes floor/event — not the direct write call
        effective = self._effective_percent()
        if self._natural_period <= 0:
            return
        self._floor = self._natural_period * (effective / 100.0)

    def _compute_floor(self, effective_pct: float) -> float:  # [I]
        # [I] reconstructed from constant blob
        if self._natural_period <= 0:
            return 0.0
        return self._natural_period * (effective_pct / 100.0)
