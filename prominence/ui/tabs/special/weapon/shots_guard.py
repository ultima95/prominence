# module: prominence.ui.tabs.special.weapon.shots_guard
# RE source: runtime.dll, module init VA 0x18363e540
# Confidence: class name, all method names/lines [C]; method bodies [I] except noted
from __future__ import annotations

import logging
from typing import Any

_log = logging.getLogger(__name__)

# [C/I] fields targeted by undo/restore operations
_LEFTOVER_FIELDS: tuple[str, ...] = (
    'volleys', 'reload', 'per_shot', 'speed', 'range_',
    'overload', 'fire_angle_rad', 'multi_target', 'blast', 'bonus',
)


class WeaponShotsGuardMixin:
    # Requires subclass to provide: _session, _write_service (via builders), _turn_rate_row [I]

    def _revert_our_writes(self) -> None:  # line 46, body 0x183631c00 [C]
        from prominence.core.services import builders as service_builders
        shots_ws  = service_builders.build_weapon_shots_write_service(self._session)   # type: ignore[attr-defined]  # [I]
        blast_ws  = service_builders.build_missile_blast_write_service(self._session)  # type: ignore[attr-defined]  # [I]
        bonuses   = self._read_live_bonuses()  # type: ignore[attr-defined]  # [I]
        self._undo_slot(shots_ws, blast_ws, bonuses)

    def lift_for_lost_access(self) -> None:  # line 71 [C]
        pass  # [I]

    def _clear_leftover(self) -> None:  # line 84 [C]
        pass  # [I]

    def _poll_swap(self) -> None:  # line 118 [C]
        pass  # [I]

    def _fresh_swap_events(self) -> None:  # line 132 [C]
        pass  # [I]

    def _on_swapped(self) -> None:  # line 147 [C]
        pass  # [I]

    def _swap_message(self) -> str:  # line 158 [C]
        return ''  # [I]

    def _start_restore(self) -> None:  # line 172 [C]
        pass  # [I]

    def _finish_restore(self) -> None:  # line 187, body 0x1836284e0 [C]
        from prominence.core.services import builders as service_builders
        shots_ws = service_builders.build_weapon_shots_write_service(self._session)   # type: ignore[attr-defined]  # [I]
        blast_ws = service_builders.build_missile_blast_write_service(self._session)  # type: ignore[attr-defined]  # [I]
        bonuses  = self._read_live_bonuses()  # type: ignore[attr-defined]  # [I]
        try:
            self._undo_slot(shots_ws, blast_ws, bonuses)
        except Exception as exc:
            _log.warning('weapon swap: could not clear %s', exc)  # [C] exact message

    def _undo_slot(  # line 212, body 0x18362ae20 [C]
        self,
        shots_ws: Any,
        blast_ws: Any,
        bonuses: Any,
    ) -> None:
        # [C] write types confirmed from decompile; offset names [I]
        if shots_ws is None:
            return
        offsets = getattr(self, '_offsets', None)  # [I]
        if offsets is None:
            return

        # write_i32 for integer fields [C]
        shots_ws.write_i32(offsets.get('volleys_offset', 0), bonuses.volleys)
        shots_ws.write_i32(offsets.get('multi_target_offset', 0), int(bonuses.multi_target))

        # write_f64 for reload/speed/time-like fields [C]
        shots_ws.write_f64(offsets.get('reload_offset', 0), bonuses.reload_ms)
        shots_ws.write_f64(offsets.get('speed_bonus_offset', 0), bonuses.speed)

        # write_f32 for float fields [C]
        shots_ws.write_f32(offsets.get('fire_angle_bonus_offset', 0), bonuses.fire_angle_rad)
        shots_ws.write_f32(offsets.get('range_bonus_offset', 0), bonuses.range_m)
        shots_ws.write_f64(offsets.get('overload_bonus_offset', 0), bonuses.overload_s)  # f64 — time-like field [C]

        if blast_ws is not None:
            blast_ws.write_f32(offsets.get('blast_bonus_offset', 0), bonuses.blast_m)

        # Update state tracking [C]
        self._note_removal_ran()   # type: ignore[attr-defined]  # [I]
        self._note_removed()       # type: ignore[attr-defined]  # [I]

    def _lock(self) -> None:    # line 271 [C]
        pass  # [I]

    def _unlock(self) -> None:  # line 278 [C]
        pass  # [I]

    # Stubs expected from subclass/mixins [I]
    def _read_live_bonuses(self) -> Any:  # [I]
        raise NotImplementedError

    def _note_removal_ran(self) -> None:  # [I]
        pass

    def _note_removed(self) -> None:  # [I]
        pass
