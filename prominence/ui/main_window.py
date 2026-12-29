from __future__ import annotations

import sys
import threading

from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtGui import QActionGroup
from PySide6.QtWidgets import (
    QApplication, QFrame, QMainWindow, QMessageBox, QProgressDialog, QVBoxLayout, QWidget,
)

from prominence.core.ct.profiles import ALL_PROFILES
from prominence.core.process.session_manager import SessionManager
from prominence.ui.camera_panel import CameraPanel
from prominence.ui.debug_window import DiagnosticsWindow
from prominence.ui.features_panel import FeaturesPanel
from prominence.ui.game_pack_editor import GamePackEditor
from prominence.ui.log_buffer import LogBuffer
from prominence.ui.session_panel import NO_PACK, SessionPanel
from prominence.ui.widgets import STYLE, Fold

_VERSION = '0.4.0-dev'


class MainWindow(QMainWindow):

    def __init__(self, settings: QSettings | None = None):
        super().__init__()
        self.setWindowTitle("Prominence Standalone")
        self._settings = settings if settings is not None else QSettings("Prominence", "Standalone")
        self._log = LogBuffer()
        self._log.install()
        self._diagnostics: DiagnosticsWindow | None = None

        self._sm = SessionManager()
        self._session_panel = SessionPanel(self._sm, self._settings)
        self._camera_panel = CameraPanel(self._sm, self._settings)
        self._features_panel = FeaturesPanel(self._sm)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(16)
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        for widget in (self._session_panel, line, self._camera_panel,
                       Fold("Other features (not working yet)", self._features_panel)):
            layout.addWidget(widget)
        layout.addStretch()
        self.setCentralWidget(central)
        self.setMinimumWidth(480)

        for panel in (self._camera_panel, self._features_panel):
            self._session_panel.attached.connect(panel.on_session_attached)
            self._session_panel.detached.connect(panel.on_session_detached)
        self._camera_panel.status_changed.connect(self._session_panel.show_camera)

        self._camera_panel.on_top.setChecked(self._settings.value("on_top", False, type=bool))
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, self._camera_panel.on_top.isChecked())
        self._camera_panel.on_top.toggled.connect(self._set_on_top)
        self._build_menu()
        QTimer.singleShot(0, self._session_panel.poll)

    # ── Menu ───────────────────────────────────────────────────────────────

    def _build_menu(self):
        setup = self.menuBar().addMenu("Setup")
        self._pack_menu = setup.addMenu("Game pack")
        self._pack_menu.aboutToShow.connect(self._fill_pack_menu)
        self._profile_menu = setup.addMenu("Profile")
        self._profile_menu.aboutToShow.connect(self._fill_profile_menu)
        setup.addAction("Fetch pack from server…").triggered.connect(self._fetch_pack)
        setup.addAction("Edit a pack…").triggered.connect(lambda: GamePackEditor(self).exec())
        setup.addSeparator()
        setup.addAction("Quit").triggered.connect(self.close)

        help_menu = self.menuBar().addMenu("Help")
        diagnostics = help_menu.addAction("Diagnostics")
        diagnostics.setShortcut("F12")
        diagnostics.triggered.connect(self._open_diagnostics)
        help_menu.addAction("About").triggered.connect(self._show_about)
        self._fill_pack_menu()
        self._fill_profile_menu()

    @staticmethod
    def _fill(menu, options, chosen, choose):
        menu.clear()
        group = QActionGroup(menu)
        for key, label in options:
            action = menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(key == chosen)
            action.triggered.connect(lambda _=False, key=key: choose(key))
            group.addAction(action)

    def _fill_pack_menu(self):
        panel = self._session_panel
        self._fill(self._pack_menu, [(NO_PACK, "None (camera only)"), *((n, n) for n in panel.packs())],
                   panel.pack_name(), panel.choose_pack)

    def _fill_profile_menu(self):
        panel = self._session_panel
        self._fill(self._profile_menu, [(p.key, p.key) for p in ALL_PROFILES], panel.profile().key, panel.choose_profile)
        if panel.pack_profile:
            self._profile_menu.addSeparator()
            self._profile_menu.addAction("Set by the game pack").setEnabled(False)
            for action in self._profile_menu.actions():
                action.setEnabled(False)

    def _fetch_pack(self):
        from prominence.game_pack_fetch import fetch_game_pack
        key = self._session_panel.profile().key
        result: dict = {}

        def run():
            try:
                result['path'] = fetch_game_pack(profile=key)
            except Exception as exc:
                result['error'] = exc

        wait = QProgressDialog("Fetching the pack…", "", 0, 0, self)
        wait.setCancelButton(None)
        wait.setWindowModality(Qt.WindowModality.WindowModal)
        thread = threading.Thread(target=run, daemon=True)
        timer = QTimer(wait)
        timer.timeout.connect(lambda: thread.is_alive() or wait.accept())
        thread.start()
        timer.start(100)
        wait.exec()
        if 'error' in result:
            QMessageBox.critical(self, "Could not fetch the pack", str(result['error']))
        elif 'path' in result:
            QMessageBox.information(self, "Pack saved", f"Saved to:\n{result['path']}\n\nChoose it under Setup, Game pack.")

    # ── Window ─────────────────────────────────────────────────────────────

    def _open_diagnostics(self):
        if self._diagnostics is None:       # one window, kept, so nothing is connected twice
            self._diagnostics = DiagnosticsWindow(_VERSION, self._sm, self._session_panel, self._camera_panel,
                                                  self._log, self)
        self._diagnostics.show()
        self._diagnostics.raise_()
        self._diagnostics.activateWindow()

    def _set_on_top(self, is_on: bool):
        self._settings.setValue("on_top", is_on)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, is_on)
        self.show()     # changing a window flag hides the window

    def closeEvent(self, event):
        self._session_panel.disconnect_game()       # puts the normal view back
        super().closeEvent(event)

    def _show_about(self):
        QMessageBox.about(self, "About Prominence Standalone",
                          f"Prominence Standalone\nVersion {_VERSION}\n\nNo subscription required.")

    @classmethod
    def run(cls, argv: list[str] | None = None) -> int:
        app = QApplication(argv if argv is not None else sys.argv)
        app.setStyle("Fusion")
        app.setStyleSheet(STYLE)
        window = cls()
        window.show()
        return app.exec()
