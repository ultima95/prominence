from __future__ import annotations

import platform
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QApplication, QDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton, QVBoxLayout,
    QWidget,
)

from prominence.core.features.auto_farm.pov_feature import LOOKING
from prominence.core.memory import camera_math
from prominence.core.process.session_manager import SessionManager
from prominence.ui.camera_panel import CameraPanel
from prominence.ui.log_buffer import LogBuffer
from prominence.ui.session_panel import SessionPanel
from prominence.ui.widgets import BAD, OK, WAIT, Fold

_MARKS = {True: ("✓", OK), None: ("…", WAIT), False: ("✗", BAD)}


class DiagnosticsWindow(QDialog):
    """Shows which step works and which does not, and collects it all for a bug report."""

    def __init__(self, version: str, session_manager: SessionManager, session_panel: SessionPanel,
                 camera_panel: CameraPanel, log: LogBuffer, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Diagnostics")
        self.resize(620, 480)
        self._version, self._sm, self._session_panel = version, session_manager, session_panel
        self._camera, self._log = camera_panel, log
        box = QVBoxLayout(self)
        box.setContentsMargins(16, 16, 16, 16)
        box.setSpacing(12)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(6)
        grid.setColumnStretch(2, 1)
        self._rows = []
        for n in range(3):
            row = (QLabel(), QLabel(), QLabel())
            row[2].setWordWrap(True)
            for column, label in enumerate(row):
                grid.addWidget(label, n, column)
            self._rows.append(row)
        self.view = QLabel()
        grid.addWidget(self.view, 3, 2)
        box.addLayout(grid)

        buttons = QHBoxLayout()
        again = QPushButton("Check again")
        again.setToolTip("Forget the camera and search for it again")
        again.clicked.connect(self._check_again)
        self.copy_button = QPushButton("Copy report")
        self.copy_button.setToolTip("Copies everything here as text, to paste into a message")
        self.copy_button.clicked.connect(self._copy)
        clear = QPushButton("Clear log")
        clear.clicked.connect(self._clear)
        for button in (again, self.copy_button):
            buttons.addWidget(button)
        buttons.addStretch()
        buttons.addWidget(clear)
        box.addLayout(buttons)

        self.log_view = QPlainTextEdit("\n".join(log.lines))
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(500)
        self.log_view.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.log_view.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.log_view.setPlaceholderText("Nothing logged yet.")
        log.line.connect(self.log_view.appendPlainText)
        box.addWidget(self.log_view, 1)
        box.addWidget(Fold("Advanced", self._build_advanced()))

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
        self._timer.start(500)
        self.refresh()

    def _build_advanced(self) -> QWidget:
        panel = QWidget()
        grid = QGridLayout(panel)
        grid.setContentsMargins(0, 0, 0, 0)
        self._inputs = {}
        for n, (key, label, tip, button, action) in enumerate((
                ("game_main", "Backup game_main", "Used only when the camera search fails. Until you disconnect.",
                 "Use", self._use_game_main),
                ("camera", "Camera address", "Reads this address and says if it is a camera. Changes nothing.",
                 "Read", self._read_camera))):
            field = QLineEdit()
            field.setPlaceholderText("0x...")
            field.setToolTip(tip)
            field.returnPressed.connect(action)
            press = QPushButton(button)
            press.setAutoDefault(False)
            press.clicked.connect(action)
            for column, widget in enumerate((QLabel(label), field, press)):
                grid.addWidget(widget, n, column)
            self._inputs[key] = field
        self.answer = QLabel()
        self.answer.setWordWrap(True)
        grid.addWidget(self.answer, 2, 1, 1, 2)
        return panel

    # ── Status ─────────────────────────────────────────────────────────────

    def _checks(self) -> list[tuple]:
        """(works, name, detail) for each step; works is None while it is still under way."""
        s = self._sm.session
        if s is None:
            return [(None, "Game", self._session_panel.title.text() + ". " + self._session_panel.detail.text()),
                    (None, "Memory access", "—"), (None, "Camera", "—")]
        camera, status = self._camera.feature.camera(s), self._camera.feature.status
        found = f"0x{camera['address']:X}, found by {camera['found_by']}" if camera else status or LOOKING
        return [(True, "Game", f"{s.profile.process_name}, pid {s.pid}"),
                (s._reader is not None, "Memory access", f"profile {s.profile_key}, pack {self._session_panel.pack_name()}"),
                (True if camera and not status else None if status in ("", LOOKING) else False, "Camera",
                 f"{found}. {status}" if camera and status else found)]

    def _view_text(self) -> str:
        camera = self._camera.feature.camera(self._sm.session) if self._sm.session else None
        if camera is None:
            return ""
        return (f"Field of view: now {camera['fov']:.0f}°, the game's own {camera['game_fov']:.0f}°.  "
                f"Distance: {camera['distance']:.0f}.")

    def refresh(self) -> None:
        for (mark, name, detail), (works, title, text) in zip(self._rows, self._checks()):
            symbol, color = _MARKS[works]
            mark.setText(symbol)
            mark.setStyleSheet(f"color: {color}; font-weight: 600;")
            name.setText(title)
            detail.setText(text)
        self.view.setText(self._view_text())

    def report(self) -> str:
        s = self._sm.session
        bases = {k: hex(v) for k, v in s._bases.items()} if s else {}
        held = [f"{name} {row.value():g}" for name, row in (("fov", self._camera.fov), ("distance", self._camera.distance))
                if row.is_on()]
        lines = [f"Prominence Standalone {self._version}, {platform.platform()}, Python {platform.python_version()}",
                 *(f"[{_MARKS[works][0]}] {name}: {detail}" for works, name, detail in self._checks()),
                 self._view_text(), f"Ticked: {', '.join(held) or 'nothing'}. Pack bases: {bases or 'none'}",
                 self._session_panel.pack_note, "", *list(self._log.lines)[-60:]]
        text = "\n".join(line for n, line in enumerate(lines) if line or n == 7)
        return text.replace(str(Path.home()), "~")      # paths carry the Windows user name

    # ── Actions ────────────────────────────────────────────────────────────

    def _check_again(self) -> None:
        self._camera.feature.look_again()
        self._camera.tick()
        self.refresh()

    def _copy(self) -> None:
        QApplication.clipboard().setText(self.report())
        self.copy_button.setText("Copied")
        QTimer.singleShot(1500, self.copy_button, lambda: self.copy_button.setText("Copy report"))

    def _clear(self) -> None:
        self._log.lines.clear()
        self.log_view.clear()

    def _address(self, key: str):
        """The typed hex address, or None after telling the user what is missing."""
        if self._sm.session is None:
            self.answer.setText("Connect to the game first.")
            return None
        try:
            value = int(self._inputs[key].text().strip(), 16)
            if 0 < value < 1 << 47:
                return value
        except ValueError:
            pass
        self.answer.setText("That is not an address. Example: 0x1410269F8")
        return None

    def _use_game_main(self) -> None:
        value = self._address("game_main")
        if value is not None:
            self._sm.session._bases['game_main'] = value
            self.answer.setText(f"game_main is 0x{value:X} until you disconnect. "
                                "It is only used if the camera search fails.")

    def _read_camera(self) -> None:
        value = self._address("camera")
        if value is None:
            return
        lens = camera_math.read_lens(self._sm.session._reader, value)
        self.answer.setText(f"0x{value:X} does not look like a camera." if lens is None else
                            f"0x{value:X} looks like a camera, with a field of view of {lens[0] * 57.29578:.0f}°.")
