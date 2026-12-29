from __future__ import annotations

import logging
from typing import Optional

from PySide6.QtCore import Qt, QTimer, Slot
from PySide6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from prominence.core.features.missile_turn_rate.engine import MissileTurnRateEngine
from prominence.core.features.pet_reattack.engine import PetReattackEngine
from prominence.core.features.skill_cooldown.engine import SkillCooldownEngine
from prominence.core.process.session_manager import SessionManager
from prominence.core.services.builders import (
    build_engine_speed_write_service,
    build_engine_turn_rate_write_service,
    build_missile_turn_rate_write_service,
    build_pet_reattack_write_service,
    build_skill_cooldown_write_service,
)

_log = logging.getLogger(__name__)

_TICK_MS = 100
_NOT_WORKING = ("These need addresses from a real game pack, and parts of them were never recovered. "
                "With the current pack they do nothing.")


def _has_values(node) -> bool:
    """True if a pack section holds any address at all."""
    if hasattr(node, '__dict__'):
        node = vars(node)
    if isinstance(node, dict):
        return any(_has_values(v) for v in node.values())
    return bool(node)


def _resolve_offset(session, attr: str) -> Optional[int]:
    """Read a flat offset from game_pack.offsets and add the game_main base."""
    try:
        offsets = session._game_pack.offsets
        raw = getattr(offsets, attr, None)
        base = session._bases.get('game_main', 0)
        if not raw or not base:     # 0 = not set; writing to game_main + 0 would corrupt the game
            return None
        return base + int(raw)
    except Exception:
        return None


class FeaturesPanel(QWidget):
    """Everything except the camera. Needs a real game pack."""

    def __init__(self, session_manager: SessionManager, parent=None):
        super().__init__(parent)
        self._sm = session_manager

        self._missile_engine = MissileTurnRateEngine()
        self._skill_cd_engine = SkillCooldownEngine()
        self._pet_engine = PetReattackEngine()

        self._build_ui()
        self._set_enabled(False)

        self._timer = QTimer(self)
        self._timer.setInterval(_TICK_MS)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    # ── UI construction ────────────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(4, 4, 4, 4)
        root.setSpacing(6)

        top = QHBoxLayout()
        left = QVBoxLayout()
        left.addWidget(self._build_engine_group())
        left.addWidget(self._build_weapon_group())
        left.addWidget(self._build_skills_pet_group())
        top.addLayout(left)
        top.addWidget(self._build_teleport_group())
        self._status = QLabel(_NOT_WORKING)
        self._status.setWordWrap(True)
        root.addWidget(self._status)
        root.addLayout(top)

    def _build_engine_group(self) -> QGroupBox:
        g = QGroupBox("Engine")
        v = QVBoxLayout(g)

        r1 = QHBoxLayout()
        self._speed_check = QCheckBox("Speed")
        self._speed_spin = QDoubleSpinBox()
        self._speed_spin.setRange(100.0, 5000.0)
        self._speed_spin.setSingleStep(50.0)
        self._speed_spin.setValue(800.0)
        self._speed_check.toggled.connect(self._on_speed_toggle)
        self._speed_spin.valueChanged.connect(self._on_speed_value)
        r1.addWidget(self._speed_check)
        r1.addWidget(self._speed_spin)
        v.addLayout(r1)

        r2 = QHBoxLayout()
        self._turn_check = QCheckBox("Turn Rate")
        self._turn_spin = QDoubleSpinBox()
        self._turn_spin.setRange(0.1, 50.0)
        self._turn_spin.setSingleStep(0.5)
        self._turn_spin.setValue(3.0)
        self._turn_spin.setDecimals(1)
        self._turn_check.toggled.connect(self._on_turn_toggle)
        self._turn_spin.valueChanged.connect(self._on_turn_value)
        r2.addWidget(self._turn_check)
        r2.addWidget(self._turn_spin)
        v.addLayout(r2)
        return g

    def _build_weapon_group(self) -> QGroupBox:
        g = QGroupBox("Weapon Mods")
        v = QVBoxLayout(g)
        r1 = QHBoxLayout()
        self._shots_check = QCheckBox("Shots +2")
        self._reload_check = QCheckBox("Reload")
        self._shots_check.toggled.connect(self._on_shots_toggle)
        self._reload_check.toggled.connect(self._on_reload_toggle)
        r1.addWidget(self._shots_check)
        r1.addWidget(self._reload_check)
        v.addLayout(r1)

        r2 = QHBoxLayout()
        self._blast_check = QCheckBox("Blast +15m")
        self._turn_wpn_check = QCheckBox("Turn")
        self._blast_check.toggled.connect(self._on_blast_toggle)
        self._turn_wpn_check.toggled.connect(self._on_turn_wpn_toggle)
        r2.addWidget(self._blast_check)
        r2.addWidget(self._turn_wpn_check)
        v.addLayout(r2)
        return g

    def _build_skills_pet_group(self) -> QGroupBox:
        g = QGroupBox("Skills && Pet")
        h = QHBoxLayout(g)
        self._cooldown_check = QCheckBox("Cooldowns")
        self._pet_check = QCheckBox("Pet %")
        self._cooldown_check.toggled.connect(self._on_cooldown_toggle)
        self._pet_check.toggled.connect(self._on_pet_toggle)
        h.addWidget(self._cooldown_check)
        h.addWidget(self._pet_check)
        return g

    def _build_teleport_group(self) -> QGroupBox:
        g = QGroupBox("Teleport")
        v = QVBoxLayout(g)
        self._teleport_list = QListWidget()
        self._teleport_list.setMinimumHeight(80)
        v.addWidget(self._teleport_list)
        self._jump_btn = QPushButton("Jump")
        self._jump_btn.clicked.connect(self._on_jump)
        v.addWidget(self._jump_btn)
        return g

    # ── Feature toggles ────────────────────────────────────────────────────

    def _session(self):
        return self._sm.session

    def _on_speed_toggle(self, checked: bool):
        session = self._session()
        if session is None:
            return
        if checked:
            ws = build_engine_speed_write_service(session)
            if ws:
                addr = _resolve_offset(session, 'engine_speed')
                if addr is not None:
                    try:
                        ws.write_f64(addr, self._speed_spin.value())
                    except Exception as exc:
                        _log.debug("engine speed write: %s", exc)
                else:
                    self._status.setText("Speed: no address in the game pack, nothing was written.")

    def _on_speed_value(self, val: float):
        if not self._speed_check.isChecked():
            return
        session = self._session()
        if session is None:
            return
        ws = build_engine_speed_write_service(session)
        if ws:
            addr = _resolve_offset(session, 'engine_speed')
            if addr is not None:
                try:
                    ws.write_f64(addr, val)
                except Exception as exc:
                    _log.debug("engine speed write: %s", exc)

    def _on_turn_toggle(self, checked: bool):
        session = self._session()
        if session is None:
            return
        if checked:
            ws = build_engine_turn_rate_write_service(session)
            if ws:
                addr = _resolve_offset(session, 'engine_turn_rate')
                if addr is not None:
                    try:
                        ws.write_f32(addr, self._turn_spin.value())
                    except Exception as exc:
                        _log.debug("engine turn rate write: %s", exc)
                else:
                    self._status.setText("Turn rate: no address in the game pack, nothing was written.")

    def _on_turn_value(self, val: float):
        if not self._turn_check.isChecked():
            return
        session = self._session()
        if session is None:
            return
        ws = build_engine_turn_rate_write_service(session)
        if ws:
            addr = _resolve_offset(session, 'engine_turn_rate')
            if addr is not None:
                try:
                    ws.write_f32(addr, val)
                except Exception as exc:
                    _log.debug("engine turn rate write: %s", exc)

    def _on_shots_toggle(self, checked: bool):
        _log.debug("weapon shots: %s", "enable" if checked else "disable")
        session = self._session()
        if session is None:
            return
        try:
            from prominence.core.services.builders import build_weapon_shots_write_service
            _ws = build_weapon_shots_write_service(session)
        except AttributeError:
            pass

    def _on_reload_toggle(self, checked: bool):
        _log.debug("weapon reload: %s", "enable" if checked else "disable")

    def _on_blast_toggle(self, checked: bool):
        _log.debug("missile blast: %s", "enable" if checked else "disable")
        session = self._session()
        if session is None:
            return
        try:
            from prominence.core.services.builders import build_missile_blast_write_service
            _ws = build_missile_blast_write_service(session)
        except AttributeError:
            pass

    def _on_turn_wpn_toggle(self, checked: bool):
        _log.debug("missile turn rate: %s", "enable" if checked else "disable")
        session = self._session()
        if session is None:
            return
        if checked:
            ws = build_missile_turn_rate_write_service(session)
            if ws:
                self._missile_engine.set_write_service(ws)
        else:
            self._missile_engine.stop()

    def _on_cooldown_toggle(self, checked: bool):
        session = self._session()
        if session is None:
            return
        if checked:
            ws = build_skill_cooldown_write_service(session)
            self._skill_cd_engine.set_write_service(ws)
        else:
            self._skill_cd_engine.set_write_service(None)

    def _on_pet_toggle(self, checked: bool):
        session = self._session()
        if session is None:
            return
        if checked:
            ws = build_pet_reattack_write_service(session)
            self._pet_engine.set_write_service(ws)
        else:
            self._pet_engine.set_write_service(None)
            self._pet_engine.stop()

    def _on_jump(self):
        item = self._teleport_list.currentItem()
        if item is not None:
            _log.debug("teleport: jump to %s", item.text())

    # ── Tick ───────────────────────────────────────────────────────────────

    def _tick(self):
        session = self._session()
        if session is None:
            return
        # Reapply POV every tick — game resets projection on map change
        self._missile_engine.tick(session)
        self._skill_cd_engine.tick(session)
        self._pet_engine.tick(session)

    # ── Session slots ──────────────────────────────────────────────────────

    @Slot(object)
    def on_session_attached(self, session):
        ready = _has_values(getattr(session._game_pack, 'offsets', None))
        self._set_enabled(ready)
        self._status.setText("" if ready else _NOT_WORKING)
        self._populate_teleport(session)

    @Slot()
    def on_session_detached(self):
        self._missile_engine.stop()
        self._pet_engine.stop()
        self._skill_cd_engine.set_write_service(None)
        self._set_enabled(False)
        self._teleport_list.clear()
        self._status.setText(_NOT_WORKING)

    # ── Helpers ────────────────────────────────────────────────────────────

    def _set_enabled(self, enabled: bool):
        for w in (
            self._speed_check, self._speed_spin,
            self._turn_check, self._turn_spin,
            self._shots_check, self._reload_check,
            self._blast_check, self._turn_wpn_check,
            self._cooldown_check, self._pet_check,
            self._jump_btn,
        ):
            w.setEnabled(enabled)
        if not enabled:
            for cb in (
                self._speed_check, self._turn_check,
                self._shots_check, self._reload_check, self._blast_check,
                self._turn_wpn_check, self._cooldown_check, self._pet_check,
            ):
                cb.blockSignals(True)
                cb.setChecked(False)
                cb.blockSignals(False)

    def _populate_teleport(self, session):
        self._teleport_list.clear()
        try:
            spots = getattr(session._game_pack, 'fast_travel_spots_json', [])
            for spot in spots:
                name = spot.name if hasattr(spot, 'name') else str(spot)
                self._teleport_list.addItem(name)
        except Exception as exc:
            _log.debug("teleport populate: %s", exc)
