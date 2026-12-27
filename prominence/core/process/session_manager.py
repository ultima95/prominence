from __future__ import annotations
import logging
import sys
from dataclasses import dataclass, field
from typing import Optional, Any

_log = logging.getLogger(__name__)


@dataclass
class AttachError(Exception):
    reason: str


@dataclass
class Session:
    """Live session: holds the reader, bases, profile, and game pack."""
    pid: int
    profile_key: str
    profile: Any = field(repr=False, default=None)
    _reader: Any = field(repr=False, default=None)
    _bases: dict = field(default_factory=dict)
    _gear: Optional[str] = None
    _game_pack: Any = field(repr=False, default=None)


class SessionManager:
    """Manages attach/detach to a running game client process."""

    def __init__(self) -> None:
        self._session: Optional[Session] = None

    @property
    def is_attached(self) -> bool:
        return self._session is not None

    @property
    def session(self) -> Optional[Session]:
        return self._session

    def find_pid(self, process_name: str) -> Optional[int]:
        """Return the PID of the first process with the given name, or None."""
        try:
            import psutil
            for p in psutil.process_iter(['pid', 'name']):
                if p.info['name'] == process_name:
                    return p.info['pid']
        except ImportError:
            # psutil not available — fall back to tasklist on Windows
            if sys.platform == 'win32':
                import subprocess
                result = subprocess.run(
                    ['tasklist', '/FI', f'IMAGENAME eq {process_name}', '/FO', 'CSV', '/NH'],
                    capture_output=True, text=True
                )
                for line in result.stdout.strip().splitlines():
                    parts = line.strip('"').split('","')
                    if len(parts) >= 2 and parts[0] == process_name:
                        return int(parts[1])
        except Exception as exc:
            _log.warning("find_pid: error searching for %s: %s", process_name, exc)
        return None

    def attach(self, profile, game_pack) -> Session:
        """
        Attach to the game client for the given profile.
        Raises AttachError if the process is not found or attach fails.
        """
        if self._session is not None:
            raise AttachError("already attached")

        pid = self.find_pid(profile.process_name)
        if pid is None:
            raise AttachError(f"process not found: {profile.process_name}")

        _log.info("attach: found %s pid=%d", profile.process_name, pid)

        # Open process reader (Windows-only; on other platforms, stubs out)
        reader = None
        if sys.platform == 'win32':
            from prominence.core.memory.reader import MemoryReader
            try:
                reader = MemoryReader(pid, profile.key)
                _log.info("attach: MemoryReader opened")
            except Exception as exc:
                raise AttachError(f"OpenProcess failed: {exc}") from exc

        # Run AOB scan via native extension (Windows-only)
        bases: dict = {}
        if sys.platform == 'win32' and reader is not None:
            from prominence.core import native_twin
            if native_twin.has(profile.key):
                native = native_twin.use(profile.key)
                host = _make_host(profile.key, reader, game_pack)
                try:
                    # _aob_native exposes 'attach' or scan functions;
                    # call the anticheat-aware attach if available
                    if hasattr(native, 'session_anticheat_allows_attach'):
                        allowed = native.session_anticheat_allows_attach(pid, profile.key, host)
                        if not allowed:
                            raise AttachError("attach refused by anticheat gate")
                    _log.info("attach: native extension ready for profile=%s", profile.key)
                except AttachError:
                    raise
                except Exception as exc:
                    _log.warning("attach: native extension error (continuing without bases): %s", exc)
            else:
                _log.warning("attach: native extension does not support profile %s", profile.key)

        session = Session(pid=pid, profile_key=profile.key, profile=profile,
                          _reader=reader, _bases=bases, _game_pack=game_pack)
        self._session = session
        _log.info("attach: session established pid=%d profile=%s", pid, profile.key)
        return session

    def detach(self) -> None:
        """Detach from the current session and clean up."""
        if self._session is None:
            return
        session = self._session
        self._session = None
        if session._reader is not None and sys.platform == 'win32':
            try:
                if hasattr(session._reader, 'close'):
                    session._reader.close()
            except Exception as exc:
                _log.warning("detach: error closing reader: %s", exc)
        _log.info("detach: session closed (pid=%d)", session.pid)


def _make_host(profile_key: str, reader: Any, game_pack: Any) -> Any:
    """Build a minimal host object for the native extension."""
    from types import SimpleNamespace
    from prominence.core.memory import q_m as anticheat_watch
    from prominence.core.memory import driver_reader

    return SimpleNamespace(
        profile_key=profile_key,
        reader=reader,
        game_pack=game_pack,
        anticheat=SimpleNamespace(
            running=anticheat_watch.running,
            refusal_message=anticheat_watch.refusal_message,
        ),
        driver=SimpleNamespace(
            DRIVER_READS_UNDER_EAC=driver_reader.DRIVER_READS_UNDER_EAC,
            ready=getattr(driver_reader, 'ready', False),
        ),
    )
