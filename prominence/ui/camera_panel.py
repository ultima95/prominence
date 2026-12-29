from __future__ import annotations

import math

from PySide6.QtCore import QSettings, QTimer, Signal, Slot
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from prominence.core.features.auto_farm.pov_feature import PovFeature
from prominence.core.memory import camera_math
from prominence.core.process.session_manager import SessionManager
from prominence.core.services.builders import build_camera_projection_write_service, build_pov_write_service
from prominence.ui.widgets import SliderRow

_TICK_MS = 100
_FOV_LOW, _FOV_HIGH = 20, 170       # slider only; the number goes from 1 to 1000
_STEPS = 1000
_RATIO = camera_math.MAX_DISTANCE / camera_math.MIN_DISTANCE


def _distance_to_step(distance: float) -> int:
    return round(_STEPS * math.log(distance / camera_math.MIN_DISTANCE, _RATIO))


def _step_to_distance(step: int) -> float:
    distance = camera_math.MIN_DISTANCE * _RATIO ** (step / _STEPS)
    return round(distance, 1 - math.floor(math.log10(distance)))        # two digits: 300, 4700, 85000


class CameraPanel(QWidget):
    """FOV and distance. What is ticked is held for as long as a game is connected."""

    status_changed = Signal(str, bool)      # text, camera is ready

    def __init__(self, session_manager: SessionManager, settings: QSettings) -> None:
        super().__init__()
        self._sm = session_manager
        self._settings = settings
        self.feature = PovFeature()
        self._status = ("", False)

        self.fov = SliderRow("Field of view", camera_math.MIN_FOV_DEG, camera_math.MAX_FOV_DEG, 100,
                             _FOV_HIGH - _FOV_LOW, lambda v: round(v) - _FOV_LOW, lambda s: s + _FOV_LOW, "°")
        self.fov.setToolTip("Bigger shows more, smaller zooms in. The game's own is about 72°. Above 180° is upside down.")
        self.distance = SliderRow("Distance", camera_math.MIN_DISTANCE, camera_math.MAX_DISTANCE, 300,
                                  _STEPS, _distance_to_step, _step_to_distance)
        self.distance.setToolTip("How far back you view from. 60 is normal.\n"
                                 "Aiming still starts at the game's own camera, so it is off at long distances.")
        self.normal_button = QPushButton("Back to normal view")
        self.normal_button.clicked.connect(self.back_to_normal)
        self.on_top = QCheckBox("Keep on top")

        bottom = QHBoxLayout()
        bottom.addWidget(self.normal_button)
        bottom.addStretch()
        bottom.addWidget(self.on_top)
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(12)
        box.addWidget(self.fov)
        box.addWidget(self.distance)
        box.addLayout(bottom)

        for key, row in (("fov", self.fov), ("distance", self.distance)):
            row.set_value(float(settings.value(key, row.value())))
            row.changed.connect(self._changed)
        self._changed()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.tick)
        self._timer.start(_TICK_MS)

    def _write_service(self, session):
        # skyclient_dx11/dreamace use agear_projection; skyclient uses agear_pov
        if session.profile_key in ('skyclient_dx11', 'dreamace'):
            return build_camera_projection_write_service(session)
        return build_pov_write_service(session)

    def _changed(self) -> None:
        self.normal_button.setEnabled(self.fov.is_on() or self.distance.is_on())
        self._settings.setValue("fov", self.fov.value())
        self._settings.setValue("distance", self.distance.value())
        session = self._sm.session
        if session is not None:
            self._restore(session, fov=not self.fov.is_on(), distance=not self.distance.is_on())
        self.tick()

    def _restore(self, session, fov: bool = True, distance: bool = True) -> None:
        ws = self._write_service(session)
        if ws is None:
            return
        if fov:
            self.feature.disable(session, ws)
        if distance:
            self.feature.set_distance(session, ws)

    def back_to_normal(self) -> None:
        self.fov.check.setChecked(False)
        self.distance.check.setChecked(False)

    def tick(self) -> None:
        """Hold the ticked values. The camera search answers over several ticks."""
        session = self._sm.session
        if session is None:
            return
        ws = self._write_service(session)
        if ws is None:
            self._report("Camera changes are not allowed for this profile.", False)
            return
        if self.fov.is_on():
            self.feature.set_fov(session, ws, self.fov.value())
        if self.distance.is_on():
            self.feature.set_distance(session, ws, self.distance.value())
        if not (self.fov.is_on() or self.distance.is_on()):
            self.feature.look(session, thorough=False)      # be ready before the first tick of a box
        self._report(self.feature.status or "Camera ready", not self.feature.status)

    def _report(self, text: str, is_ready: bool) -> None:
        if (text, is_ready) != self._status:
            self._status = (text, is_ready)
            self.status_changed.emit(text, is_ready)

    @Slot(object)
    def on_session_attached(self, session) -> None:
        self._status = ("", False)
        self.tick()

    @Slot()
    def on_session_detached(self) -> None:
        """Runs while the session is still alive. Ticks stay, so a new connection picks them up again."""
        if self._sm.session is not None:
            self._restore(self._sm.session)
        self.feature.reset()
