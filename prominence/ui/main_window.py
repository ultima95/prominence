from __future__ import annotations

import sys

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from prominence.ui.debug_window import DebugWindow
from prominence.ui.features_panel import FeaturesPanel
from prominence.ui.game_pack_editor import GamePackEditor
from prominence.ui.session_panel import SessionPanel

_VERSION = '0.1.0-standalone'


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Prominence Standalone")

        self._session_panel = SessionPanel()
        self._features_panel = FeaturesPanel(self._session_panel.session_manager)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(0)
        layout.addWidget(self._session_panel, stretch=0)
        layout.addWidget(self._features_panel, stretch=1)
        self.setCentralWidget(central)

        self._session_panel.attached.connect(self._features_panel.on_session_attached)
        self._session_panel.detached.connect(self._features_panel.on_session_detached)

        self._build_menu()

    def _build_menu(self):
        bar = self.menuBar()

        file_menu = bar.addMenu("File")
        quit_act = file_menu.addAction("Quit")
        quit_act.triggered.connect(self.close)

        edit_menu = bar.addMenu("Edit")
        gpe_act = edit_menu.addAction("GamePack Editor…")
        gpe_act.triggered.connect(self._open_gamepack_editor)
        dbg_act = edit_menu.addAction("Debug Window…")
        dbg_act.triggered.connect(self._open_debug)

        help_menu = bar.addMenu("Help")
        about_act = help_menu.addAction("About")
        about_act.triggered.connect(self._show_about)

    def _open_debug(self):
        dlg = DebugWindow(self._session_panel.session_manager, self)
        dlg.show()

    def _open_gamepack_editor(self):
        dlg = GamePackEditor(self)
        dlg.exec()

    def _show_about(self):
        QMessageBox.about(
            self,
            "About Prominence Standalone",
            f"Prominence Standalone\nVersion {_VERSION}\n\nNo subscription required.",
        )

    @classmethod
    def run(cls, argv: list[str] | None = None) -> int:
        app = QApplication(argv if argv is not None else sys.argv)
        window = cls()
        window.show()
        return app.exec()
