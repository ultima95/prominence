# module: prominence.ui.tabs.special.weapon.shots_panel
# RE source: runtime.dll, module init VA 0x18366cd90
# Confidence: class name, all method names/lines [C]; bodies [I] except noted
from __future__ import annotations

import logging
from typing import Any

from prominence.ui.tabs.special.weapon.shots_guard import WeaponShotsGuardMixin

_log = logging.getLogger(__name__)

# [C] module-level string constants recovered from binary
_INSTR_READ    = 'instruction.weapon_shots.read'
_INSTR_WRITTEN = 'instruction.weapon_shots.written'
_WRITE_KEY     = 'weapon_shots.write'
_BLAST_LOWERED = 'weapon_blast_lowered'


class WeaponShotsPanel(
    WeaponShotsGuardMixin,
    # WeaponCapKeeperMixin,    [I] mixin not yet decompiled
    # WeaponPresetHooksMixin,  [I]
    # WeaponZeroIntervalGuardMixin,  [I]
):
    def _on_apply(self) -> None:  # body 0x1836457f0 → 0x1836541c0 [C]
        self._run_apply()

    def _run_apply(self) -> None:  # line 322, body 0x183654770 [C]
        from prominence.core.services import builders as service_builders
        shots_ws = service_builders.build_weapon_shots_write_service(self._session)   # type: ignore[attr-defined]  # [I]
        blast_ws = service_builders.build_missile_blast_write_service(self._session)  # type: ignore[attr-defined]  # [I]

        # [C] recheck/apply sequence confirmed from decompile
        bonuses  = self._read_live_bonuses()  # type: ignore[attr-defined]  # [I]
        self._reset_for_apply()      # [I]
        self._save_turn_rate()
        self._commit_inputs()        # [I]

        offsets = getattr(self, '_offsets', {})  # [I]

        if shots_ws is not None:
            # write_i32: integer fields [C]
            shots_ws.write_i32(offsets.get('volleys_offset', 0), bonuses.volleys)
            shots_ws.write_i32(offsets.get('multi_target_offset', 0), int(bonuses.multi_target))

            # write_f64: reload/time-like [C]
            shots_ws.write_f64(offsets.get('reload_offset', 0), bonuses.reload_ms)
            shots_ws.write_f64(offsets.get('per_shot_offset', 0), bonuses.per_shot)
            shots_ws.write_f64(offsets.get('speed_bonus_offset', 0), bonuses.speed)
            shots_ws.write_f64(offsets.get('overload_bonus_offset', 0), bonuses.overload_s)

            # write_f32: float fields [C]
            shots_ws.write_f32(offsets.get('fire_angle_bonus_offset', 0), bonuses.fire_angle_rad)
            shots_ws.write_f32(offsets.get('range_bonus_offset', 0), bonuses.range_m)

        if blast_ws is not None:
            blast_ws.write_f32(offsets.get('blast_bonus_offset', 0), bonuses.blast_m)

        self._resync_after_apply()
        _log.info(_WRITE_KEY)  # [C] 'weapon_shots.write' log key

    def _save_turn_rate(self) -> None:  # line 445, body 0x18365f570 [C]
        # Updates _turn_rate_row with set_bonus_deg/supported/set_ state [C]; body [I]
        turn_rate_row = getattr(self, '_turn_rate_row', None)
        if turn_rate_row is not None:
            pass  # [I]

    def _seed_turn_rate(self) -> None:  # line 429, body 0x18365e6f0 [C]
        pass  # [I]

    def _reset_turn_rate(self) -> None:  # line 438, body 0x18365efc0 [C]
        pass  # [I]

    def _resync_after_apply(self) -> None:  # [C]
        pass  # [I]

    def remove_writes_now(self) -> None:  # line 462, body 0x183661470 [C]
        self._remove_blast_before_detach()
        self._revert_our_writes()

    def _remove_blast_before_detach(self) -> None:  # body 0x1836626a0 [C]
        self._remove_blast_now()

    def _remove_blast_now(self) -> None:  # line 480, body 0x183662e20 [C]
        from prominence.core.services import builders as service_builders
        blast_ws = service_builders.build_missile_blast_write_service(self._session)  # type: ignore[attr-defined]  # [I]
        if blast_ws is None:
            return
        bonuses = self._read_live_bonuses()  # type: ignore[attr-defined]  # [I]
        offsets = getattr(self, '_offsets', {})
        blast_ws.write_f32(offsets.get('blast_bonus_offset', 0), bonuses.blast_m)  # [C] write_f32 for blast
        self._note_removed()

    def _on_gear_changed(self) -> None:  # [C]
        pass  # [I]

    def _on_read(self) -> None:  # body 0x183653e80 [C]
        pass  # [I]

    # Stubs for mixin dependencies [I]
    def _reset_for_apply(self) -> None:  # [I]
        pass

    def _commit_inputs(self) -> None:  # [I]
        pass
