from __future__ import annotations

import logging
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from PySide6.QtCore import QSettings, QTimer, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from prominence.core.ct.profiles import PROFILES_BY_KEY
from prominence.core.process.session_manager import AttachError, SessionManager
from prominence.game_pack_local import available_packs, load_game_pack
from prominence.ui.widgets import BAD, OK, WAIT

_log = logging.getLogger(__name__)

DEFAULT_PROFILE = 'skyclient_dx11'
NO_PACK = 'none'
_POLL_MS = 2000


def find_game_packs_dir() -> Path:
    # sys.argv[0] = original .exe path in Nuitka onefile (most reliable)
    # sys.executable may point to temp extraction dir in Nuitka onefile
    candidates = [
        Path(sys.argv[0]).resolve().parent / 'game_packs',            # next to onefile .exe
        Path(sys.executable).parent / 'game_packs',                   # sys.executable fallback
        Path(sys.executable).parent / 'data' / 'game_packs',          # source/dev
        Path(__file__).resolve().parents[2] / 'data' / 'game_packs',  # source fallback
    ]
    return next((c for c in candidates if c.exists()), candidates[0])


class SessionPanel(QWidget):
    """Connects to the game by itself, and says in words what is going on."""

    attached = Signal(object)   # Session
    detached = Signal()         # emitted while the session is still alive

    def __init__(self, session_manager: SessionManager, settings: QSettings) -> None:
        super().__init__()
        self._sm = session_manager
        self._settings = settings
        self._auto = True           # off after Disconnect, so the app does not reconnect against the user
        self.pack_note = ""
        self.pack_profile: Optional[str] = None

        self._dot = QLabel("●")
        self.title = QLabel()
        self.title.setObjectName('title')
        self.detail = QLabel()
        self.detail.setWordWrap(True)
        self.button = QPushButton()
        self.button.clicked.connect(self._on_button)
        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(self._dot)
        top.addWidget(self.title, 1)
        top.addWidget(self.button)
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(4)
        box.addLayout(top)
        box.addWidget(self.detail)

        self._show_waiting()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.poll)
        self._timer.start(_POLL_MS)

    # ── Pack and profile ───────────────────────────────────────────────────

    def packs(self) -> dict[str, Path]:
        return available_packs(find_game_packs_dir())

    def pack_name(self) -> str:
        """The chosen pack, the first one if none was chosen yet, or NO_PACK."""
        packs = self.packs()
        chosen = self._settings.value('pack', '')
        return chosen if chosen == NO_PACK or chosen in packs else next(iter(packs), NO_PACK)

    def choose_pack(self, name: str) -> None:
        self._settings.setValue('pack', name)
        self._reconnect()

    def choose_profile(self, key: str) -> None:
        self._settings.setValue('profile', key)
        self._reconnect()

    def _load_pack(self) -> SimpleNamespace:
        name, self.pack_note = self.pack_name(), ""
        if name != NO_PACK:
            try:
                return load_game_pack(self.packs()[name])
            except Exception as exc:
                self.pack_note = f"Game pack \"{name}\" could not be read ({exc}). Field of view and distance still work."
                _log.warning("session_panel: %s", self.pack_note)
        return SimpleNamespace()

    def profile(self, pack: Optional[SimpleNamespace] = None):
        """The pack's profile if it names one, since its addresses only fit that; else the chosen one."""
        pack = self._load_pack() if pack is None else pack
        named = getattr(pack, 'profile', None)
        self.pack_profile = named if named in PROFILES_BY_KEY else None
        chosen = self._settings.value('profile', DEFAULT_PROFILE)
        return PROFILES_BY_KEY.get(self.pack_profile or chosen) or PROFILES_BY_KEY[DEFAULT_PROFILE]

    # ── Connection ─────────────────────────────────────────────────────────

    def poll(self) -> None:
        if self._sm.is_attached:
            if not self._sm.is_running():
                _log.info("the game closed")
                self.disconnect_game()
                self._show_waiting()
        elif self._auto:
            self._connect_game()

    def _connect_game(self) -> None:
        pack = self._load_pack()
        profile = self.profile(pack)
        if self._sm.find_pid(profile.process_name) is None:
            self._show_waiting(profile.process_name)
            return
        try:
            session = self._sm.attach(profile, pack)
        except Exception as exc:
            reason = exc.reason if isinstance(exc, AttachError) else str(exc)
            _log.warning("could not connect: %s", reason)
            self._show(BAD, "Could not connect", reason, "")
            return
        self._show(WAIT, f"Connected to {Path(profile.process_name).stem}", self.pack_note, "Disconnect")
        self.attached.emit(session)

    def disconnect_game(self) -> None:
        if self._sm.is_attached:
            self.detached.emit()    # first: listeners restore the game's view through the live session
            self._sm.detach()

    def _reconnect(self) -> None:
        was_attached = self._sm.is_attached
        self.disconnect_game()
        if was_attached or self._auto:
            self.poll()

    def _on_button(self) -> None:
        self._auto = not self._sm.is_attached
        if self._auto:
            self._show_waiting()
            self.poll()
        else:
            self.disconnect_game()
            self._show(WAIT, "Disconnected", "The normal view is back.", "Connect")

    # ── Display ────────────────────────────────────────────────────────────

    def _show(self, color: str, title: str, detail: str, button: str) -> None:
        self._dot.setStyleSheet(f"color: {color};")
        self.title.setText(title)
        self.detail.setText(detail)
        self.button.setText(button)
        self.button.setVisible(bool(button))

    def _show_waiting(self, process_name: str = 'SkyClient.exe') -> None:
        self._show(WAIT, "Waiting for the game", f"Start {process_name} and this connects by itself.", "")

    def show_camera(self, text: str, is_ready: bool) -> None:
        if self._sm.is_attached:
            self._dot.setStyleSheet(f"color: {OK if is_ready else WAIT};")
            self.detail.setText("\n".join(filter(None, (text, self.pack_note))))
