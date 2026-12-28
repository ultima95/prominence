from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from prominence.core.ct.profiles import ALL_PROFILES
from prominence.core.process.session_manager import AttachError, Session, SessionManager
from prominence.game_pack_local import available_packs, load_game_pack

_log = logging.getLogger(__name__)

def _find_game_packs_dir() -> Path:
    # sys.argv[0] = original .exe path in Nuitka onefile (most reliable)
    # sys.executable may point to temp extraction dir in Nuitka onefile
    candidates = [
        Path(sys.argv[0]).resolve().parent / 'game_packs',            # next to onefile .exe
        Path(sys.executable).parent / 'game_packs',                   # sys.executable fallback
        Path(sys.executable).parent / 'data' / 'game_packs',          # source/dev
        Path(__file__).resolve().parents[2] / 'data' / 'game_packs',  # source fallback
    ]
    for c in candidates:
        if c.exists():
            _log.debug('game_packs dir: %s', c)
            return c
    _log.warning('game_packs dir not found; searched: %s', [str(c) for c in candidates])
    return candidates[0]


class SessionPanel(QWidget):
    attached = Signal(object)   # Session
    detached = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._sm = SessionManager()
        self._build_ui()
        self._refresh_packs()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(6, 4, 6, 4)
        root.setSpacing(4)

        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Profile:"))
        self._profile_combo = QComboBox()
        for p in ALL_PROFILES:
            self._profile_combo.addItem(p.key, userData=p)
        row1.addWidget(self._profile_combo)

        row1.addWidget(QLabel("Pack:"))
        self._pack_combo = QComboBox()
        row1.addWidget(self._pack_combo)

        self._btn = QPushButton("Attach")
        self._btn.clicked.connect(self._on_btn)
        row1.addWidget(self._btn)
        fetch_btn = QPushButton("Fetch Pack…")
        fetch_btn.setToolTip("Download GamePack from server using saved credentials")
        fetch_btn.clicked.connect(self._fetch_game_pack)
        row1.addWidget(fetch_btn)
        row1.addStretch()
        root.addLayout(row1)

        self._status_label = QLabel("○ Not attached")
        root.addWidget(self._status_label)

    def _refresh_packs(self):
        self._pack_combo.clear()
        data_dir = _find_game_packs_dir()
        packs = available_packs(data_dir)
        for name, path in packs.items():
            self._pack_combo.addItem(name, userData=path)
        if not packs:
            self._pack_combo.addItem(f"(no packs in {data_dir})", userData=None)

    def _on_btn(self):
        if self._sm.is_attached:
            self._do_detach()
        else:
            self._do_attach()

    def _do_attach(self):
        profile = self._profile_combo.currentData()
        pack_path: Optional[Path] = self._pack_combo.currentData()
        if profile is None:
            QMessageBox.warning(self, "Attach", "No profile selected.")
            return
        if pack_path is None:
            QMessageBox.warning(self, "Attach", "No game pack selected.")
            return
        try:
            game_pack = load_game_pack(pack_path)
            session = self._sm.attach(profile, game_pack)
        except AttachError as exc:
            QMessageBox.critical(self, "Attach failed", str(exc.reason))
            return
        except Exception as exc:
            QMessageBox.critical(self, "Attach failed", str(exc))
            return
        self._status_label.setText(f"● Attached (pid {session.pid})")
        self._btn.setText("Detach")
        self.attached.emit(session)
        _log.info("session_panel: attached pid=%d", session.pid)

    def _do_detach(self):
        self._sm.detach()
        self._status_label.setText("○ Not attached")
        self._btn.setText("Attach")
        self.detached.emit()
        _log.info("session_panel: detached")

    def _fetch_game_pack(self):
        profile = self._profile_combo.currentData()
        profile_key = profile.key if profile else 'skyclient_dx11'
        try:
            from prominence.game_pack_fetch import fetch_game_pack
            from PySide6.QtWidgets import QProgressDialog
            from PySide6.QtCore import Qt
            dlg = QProgressDialog("Fetching GamePack from server…", None, 0, 0, self)
            dlg.setWindowModality(Qt.WindowModality.WindowModal)
            dlg.show()
            import threading
            result = [None, None]
            def _run():
                try:
                    result[0] = fetch_game_pack(profile=profile_key)
                except Exception as exc:
                    result[1] = exc
            t = threading.Thread(target=_run, daemon=True)
            t.start()
            while t.is_alive():
                __import__('time').sleep(0.1)
                from PySide6.QtWidgets import QApplication
                QApplication.processEvents()
            dlg.close()
            if result[1]:
                QMessageBox.critical(self, "Fetch Failed", str(result[1]))
            else:
                QMessageBox.information(self, "GamePack Saved",
                    f"Saved to:\n{result[0]}\n\nRefreshing pack list…")
                self._refresh_packs()
        except Exception as exc:
            QMessageBox.critical(self, "Error", str(exc))

    @property
    def session_manager(self) -> SessionManager:
        return self._sm
