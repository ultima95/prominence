# module: prominence.logging_setup
# RE source: runtime.dll, source path prominence\logging_setup.py
# Constant slots base VA 0x1853c5a50, 415 slots — extremely high fidelity recovery
# Confidence: [C] all class/method names, line numbers, string literals, imports confirmed
#             [I] method bodies where only structure is known
from __future__ import annotations

import contextlib
import dataclasses
import logging
import logging.handlers
import os
import re
import secrets
import struct
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QObject, Signal  # type: ignore[import]

from prominence import _build_mode
from prominence import l_a as log_encryption
from prominence.log_traceback_text import (  # type: ignore[import]
    CUT_MARKER,
    MAX_TRACEBACK_CHARS,
    format_bounded_traceback,
)

# ── Constants ──────────────────────────────────────────────────────────────────

DIAG_LOGGER_PREFIX = 'DIAG'  # [C]

_LOG_RETENTION_DAYS = 14      # [C] slot 329 value 14
_MAX_PAYLOAD        = 104857600   # [C] slot 326 = 100 MiB
_SEGMENT_SIZE       = 65536       # [C] slot 330
_BUF_SIZE           = 8192        # [C] slot 328
_FLUSHER_WAIT       = 2.0         # [C] slot 329 float 2.0

# Format strings [C]
_LOG_FORMAT  = '%(asctime)s %(levelname)-7s [%(session_id)s] [%(name)s] %(message)s'
_TIME_FORMAT = '%H:%M:%S'    # [C]
_DATE_FORMAT = '%Y-%m-%d'    # [C]
_HOUR_FORMAT = '%H'          # [C] hourly log file key

# Log file/dir scan patterns [C]
_FILE_PATTERN = r'^\d\d(\.log|-.+\.plog)$'
_DIR_PATTERN  = r'^\d{4}-\d{2}-\d{2}$'

# Sensitive-data redaction regexes [C] — compiled once at module load
_REDACT_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r'(?i)\b(bearer|token|password|secret|authorization|cookie)\s*[=:]\s*\S+'),
     r'\1=<redacted>'),
    (re.compile(r'\beyJ[A-Za-z0-9_-]{16,}(?:\.[A-Za-z0-9_-]+){1,2}\b'), '<token>'),
    (re.compile(r'(?i)\bhttps?://[^\s\'"]+'),  '<url>'),
    (re.compile(r'(?i)(?:[A-Z]:\\|\\\\)[^\r\n\'"]+'), '<path>'),
    (re.compile(r'\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b'), '<email>'),
    (re.compile(r'(?i)\b(?:[0-9a-f]{2}:){5}[0-9a-f]{2}\b'), '<mac>'),
    (re.compile(r'(?i)\b0x[0-9a-f]{6,}\b'), '<address>'),
]

# File path shortener: `File "..."` traceback lines [C] regex
_FILE_RE = re.compile(r'File "([^"]+)"', flags=re.IGNORECASE)

MSG_CONFIGURED_DEBUG   = 'logging configured: mode=debug built_exe=%s exe=%s install_root=%s log_root=%s'  # [C]
MSG_CONFIGURED_RELEASE = 'logging configured: mode=release built_exe=%s'  # [C]
MSG_DIR_REJECTED       = 'log dir rejected -> %s'  # [C]

# Module-level session id state [C]
_session_id: str = '-'  # [C] default separator

# ── Helper functions ───────────────────────────────────────────────────────────

def _sanitize(value: str) -> str:  # was: AM, line 43 [C]
    """Redacts sensitive data from log values."""
    # USER env redaction [C]
    user = os.environ.get('USER') or os.environ.get('USERNAME', '')
    if user:
        value = re.sub(re.escape(user), '<user>', value, flags=re.IGNORECASE)
    for pattern, replacement in _REDACT_PATTERNS:
        value = pattern.sub(replacement, value)
    return value


def _shorten_path(match: re.Match) -> str:  # was: AX, line 53 [C]
    """Shortens traceback file paths to relative prominence/ path."""
    path = match.group(1).replace('\\', '/')
    idx = path.rfind('/prominence/')
    if idx != -1:
        path = path[idx + 1:].rsplit('/', 1)[-1]  # [I] exact rsplit logic inferred
    return f'File "{path}"'


def _format_exc(exc_info: object) -> str:  # was: AY, line 59 [C]
    if not exc_info:
        return ''
    return format_bounded_traceback(exc_info, MAX_TRACEBACK_CHARS, CUT_MARKER)  # [I] signature inferred


def set_session_id(sid: str) -> None:  # line 98 [C]
    global _session_id
    _session_id = str(sid) + '-'  # [C] appends '-' separator


# ── Path / directory helpers ───────────────────────────────────────────────────

def _candidate_dirs() -> list[Path]:  # was: Ac, line 112 [C]
    candidates: list[Path] = []
    local = os.environ.get('LOCALAPPDATA')
    if local:
        candidates.append(Path(local) / 'prominence')
    candidates.append(Path.home() / 'prominence')
    candidates.append(Path(tempfile.gettempdir()) / 'prominence-logs')
    return candidates


def _find_log_root() -> tuple[Path | None, str]:  # was: Ad, line 126 [C]
    """Returns (writable path, last error string)."""
    last_error = ''
    for candidate in _candidate_dirs():
        try:
            candidate.mkdir(parents=True, exist_ok=True)
            probe = candidate / '.write_probe'
            probe.write_text('ok', encoding='utf-8')
            probe.unlink(missing_ok=True)
            return candidate, ''
        except Exception as exc:
            last_error = str(exc)
    return None, last_error


def _fix_acls(root: Path) -> None:  # was: Af, line 145 [C]
    """Runs icacls to restrict directory permissions to SYSTEM + Admins."""
    try:
        subprocess.run(
            ['icacls', str(root),
             '/inheritance:r',
             '/grant:r', f'*S-1-5-18:(OI)(CI)F',
             '/grant:r', f'*S-1-5-32-544:(OI)(CI)F'],
            check=True,
            capture_output=True,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW,  # type: ignore[attr-defined]
        )
    except subprocess.SubprocessError:
        pass


def _is_reparse(entry: os.DirEntry) -> bool:  # was: AO, line 158 [C]
    """Returns True if entry is a reparse point (symlink-like)."""
    if entry.is_symlink():
        return True
    try:
        return bool(entry.stat(follow_symlinks=False).st_file_attributes & 1024)
    except OSError:
        return False


def _scan_log_dirs(root: Path) -> list[os.DirEntry]:  # was: Ai, line 168 [C]
    result = []
    try:
        for entry in os.scandir(root):
            if entry.is_dir() and not _is_reparse(entry) and re.match(_DIR_PATTERN, entry.name):
                result.append(entry)
    except OSError:
        pass
    return result


def _rotate_old(root: Path, keep: int = 1) -> None:  # was: AP, line 190 [C]
    now = datetime.now()
    cutoff = now - timedelta(days=_LOG_RETENTION_DAYS)
    dirs = _scan_log_dirs(root)
    for d in sorted(dirs, key=lambda e: e.stat().st_mtime):
        mtime = datetime.fromtimestamp(d.stat().st_mtime)
        if mtime < cutoff:
            with contextlib.suppress(OSError):
                import shutil
                shutil.rmtree(d.path)


_log_root_cache: Path | None = None

def log_root() -> Path | None:  # line 216 [C]
    global _log_root_cache
    if _log_root_cache is None:
        path, err = _find_log_root()
        if path is None:
            logging.getLogger('prominence.logging_setup').warning(
                'No writable log directory found (last error: %s)', err
            )
        _log_root_cache = path
    return _log_root_cache


# ── Filter / Formatter classes ─────────────────────────────────────────────────

class SessionIdFilter(logging.Filter):  # was: AV, line 37 [C]
    """Injects session_id into every log record."""

    def filter(self, record: logging.LogRecord) -> bool:  # line 39 [C]
        record.session_id = _session_id  # [C] 'session_id' attribute name confirmed
        return True


class BoundedTracebackFilter(logging.Filter):  # was: AN, line 65 [C]
    """Appends bounded traceback text to records that carry exc_info."""

    def filter(self, record: logging.LogRecord) -> bool:  # line 67 [C]
        if record.exc_info:
            record.diag_traceback = _format_exc(record.exc_info)  # [C] 'diag_traceback' attr
        else:
            record.diag_traceback = ''
        return True


class LogFormatter(logging.Formatter):  # was: AZ, line 82 [C]
    """Main log formatter; redacts sensitive data."""

    def format(self, record: logging.LogRecord) -> str:  # line 84 [C]
        msg = record.getMessage()
        record.msg = _sanitize(msg)
        record.args = None
        # Append exc_info + stack_info if present [C]
        parts = [super().format(record)]
        exc_text = getattr(record, 'exc_text', None)
        if exc_text:
            parts.append(f' ({exc_text})')  # [C] slot: ' (' + ')'
        stack = getattr(record, 'stack_info', None)
        if stack:
            parts.append(stack)
        # Shorten file paths [C]
        result = ''.join(parts)
        result = _FILE_RE.sub(_shorten_path, result)
        return result


class DiagLevelFilter(logging.Filter):  # was: Aa, line 90 [C]
    """Passes only WARNING+ records; passes DIAG_ prefixed loggers always."""

    def filter(self, record: logging.LogRecord) -> bool:  # line 92 [C]
        if record.levelno >= logging.WARNING:
            return True
        name = getattr(record, 'name', '')
        return name.startswith(DIAG_LOGGER_PREFIX)  # [C]


# ── Plain plaintext file handler ───────────────────────────────────────────────

class PlaintextFileHandler(logging.Handler):  # was: Aj, line 222 [C]
    """Hourly rotating plaintext .log handler."""

    def __init__(self, root_dir: Path, encoding: str = 'utf-8') -> None:  # line 224 [C]
        super().__init__()
        self._root_dir  = root_dir     # [C]
        self._encoding  = encoding     # [C]
        self._current_key: str | None = None   # [C]
        self._stream    = None         # [C]

    def _resolve_target(self) -> Path:  # line 231 [C]
        date_dir = datetime.now().strftime(_DATE_FORMAT)   # [C]
        hour_key = datetime.now().strftime(_HOUR_FORMAT)   # [C] '%H'
        return self._root_dir / date_dir / (hour_key + '.log')  # [C] '.log' suffix

    def _ensure_open(self) -> None:  # line 237 [C]
        target = self._resolve_target()
        key = str(target)
        if key != self._current_key:
            if self._stream is not None:
                with contextlib.suppress(OSError):
                    self._stream.close()
            target.parent.mkdir(parents=True, exist_ok=True)
            self._stream = open(target, 'a', encoding=self._encoding)  # [C] 'a' mode
            self._current_key = key

    def emit(self, record: logging.LogRecord) -> None:  # line 251 [C]
        try:
            self._ensure_open()
            msg = self.format(record)
            self._stream.write(msg + '\n')  # [I]
            self._stream.flush()            # [C]
        except Exception:
            self.handleError(record)        # [C]

    def close(self) -> None:  # line 261 [C]
        with contextlib.suppress(OSError):
            if self._stream is not None:
                self._stream.close()
        super().close()


# ── Encrypted .plog handler ────────────────────────────────────────────────────

class EncryptedLogHandler(logging.Handler):  # was: Ak, line 271 [C]
    """Writes encrypted ChaCha20/HMAC .plog files via prominence.l_a."""

    def __init__(  # line 271 [C] — (self, root_dir, clock, flusher_thread)
        self,
        root_dir: Path,
        clock=time.monotonic,
        flusher_thread: bool = True,
    ) -> None:
        super().__init__()
        self._root_dir            = root_dir       # [C]
        self._clock               = clock           # [C]
        self._diag_lines: list    = []              # [C]
        self._diag_bytes: int     = 0               # [C]
        self._diag_since: float   = clock()         # [C]
        self._use_flusher_thread  = flusher_thread  # [C]
        self._flusher: threading.Thread | None = None  # [C]
        self._flusher_wake        = threading.Event()  # [C]
        self._stop_flusher        = threading.Event()  # [C]
        self._segment_id          = secrets.token_hex(4)  # [C] token_hex(4)
        self._current_path: Path | None = None          # [C]
        self._sequence: int       = 0               # [C]
        self._previous_frame_hash = b'\x00' * 32    # [C] 32 zero bytes
        self._error_count: int    = 0               # [C]
        self._written: int        = 0               # [C]
        self._stream              = None            # [I]
        self._lock                = threading.Lock()  # [I]

    @property
    def current_path(self) -> Path | None:  # line 294 [C]
        return self._current_path

    def _resolve_target(self) -> Path:  # line 297 [C]
        date_dir = datetime.now().strftime(_DATE_FORMAT)
        hour_key = datetime.now().strftime(_HOUR_FORMAT)
        fname = f'{hour_key}-{self._segment_id}.plog'  # [C] '.plog' suffix
        return self._root_dir / date_dir / fname

    def _ensure_open(self, rotate: bool = False) -> None:  # line 304 [C]
        target = self._resolve_target()
        if rotate or self._stream is None or self._current_path != target:
            if self._stream is not None:
                with contextlib.suppress(OSError):
                    self._stream.close()
            target.parent.mkdir(parents=True, exist_ok=True)
            with contextlib.suppress(FileExistsError):
                _rotate_old(self._root_dir)  # [C] AP(keep=...)
            self._stream = open(target, 'xb')  # [C] 'xb' exclusive binary create
            self._stream.write(log_encryption.FILE_HEADER)  # [C]
            self._current_path = target

    def _encrypt(self, plaintext: bytes) -> bytes:  # line 327 [C]
        return log_encryption.encrypt_record(  # [C]
            plaintext, self._sequence, self._previous_frame_hash
        )

    def _write_record(self, plaintext: bytes, rotate: bool = False) -> None:  # line 330 [C]
        # Format: [u32 BE len][u64 BE seq] + ciphertext [C from plog_layout_verified.txt]
        self._ensure_open(rotate=rotate)
        ciphertext = self._encrypt(plaintext)
        header = struct.pack('>IQ', len(ciphertext), self._sequence)
        self._stream.write(header + ciphertext)
        self._sequence += 1
        self._written  += len(header) + len(ciphertext)

    def emit(self, record: logging.LogRecord) -> None:  # line 348 [C]
        try:
            msg = self.format(record)
            plaintext = msg.encode(errors='replace')  # [C] encode + 'replace'
            plaintext = plaintext.decode('utf-8', errors='ignore').encode()  # [C] decode('ignore')
            with self._lock:
                self._flush_diag()
                self._write_record(plaintext)
            self._wake_flusher()  # [C]
        except Exception:
            self._error_count += 1
            self.handleError(record)

    def _flush_diag(self) -> None:  # line 369 [C]
        # Flush accumulated diag lines into record [I] exact logic
        self._diag_lines.clear()
        self._diag_bytes = 0

    def flush(self) -> None:  # line 377 [C]
        with self._lock:  # [C] acquire/release
            if self._stream is not None:
                with contextlib.suppress(OSError):
                    self._stream.flush()

    def _wake_flusher(self) -> None:  # line 384 [C]
        if not self._flusher_wake.is_set():  # [C]
            if self._use_flusher_thread and self._flusher is None:
                self._flusher = threading.Thread(
                    target=self._flusher_loop,
                    name='log-diag-flusher',  # [C] exact thread name
                    daemon=True,
                )
                self._flusher.start()
            self._flusher_wake.set()  # [C]

    def _flusher_loop(self) -> None:  # line 396 [C]
        while not self._stop_flusher.is_set():
            self._flusher_wake.wait(timeout=_FLUSHER_WAIT)  # [C] wait
            self._flusher_wake.clear()
            self.flush()

    def close(self) -> None:  # line 413 [C]
        self._stop_flusher.set()
        self._flusher_wake.set()
        if self._flusher is not None:
            self._flusher.join(timeout=5.0)
        with contextlib.suppress(OSError):
            if self._stream is not None:
                self._stream.close()
        super().close()


# ── DiagRecord ─────────────────────────────────────────────────────────────────

@dataclasses.dataclass
class DiagRecord:  # was: Al, line 427 [C]
    time: float
    level: str
    levelno: int
    session: str
    logger: str
    message: str

    def as_text(self) -> str:  # line 435 [C]
        # Format: `time <7 [session] [logger] message` [C]
        return f'{self.time} {self.level:<7} [{self.session}] [{self.logger}] {self.message}'


# ── Qt signal handler ──────────────────────────────────────────────────────────

class QtSignalHandler(logging.Handler, QObject):  # was: Am, line 438 [C]
    record = Signal(DiagRecord)  # [C] Signal emitting DiagRecord

    def __init__(self) -> None:  # line 441 [C]
        logging.Handler.__init__(self)
        QObject.__init__(self)
        self.setFormatter(logging.Formatter(_LOG_FORMAT))  # [C] setFormatter(Formatter(...))

    def emit(self, record: logging.LogRecord) -> None:  # line 446 [C]
        try:
            fmt = self.formatter
            t = fmt.formatTime(record) if fmt else ''  # [C] formatTime
            diag = DiagRecord(
                time=t,
                level=record.levelname,
                levelno=record.levelno,
                session=getattr(record, 'session_id', '-'),
                logger=record.name,
                message=record.getMessage(),
            )
            self.record.emit(diag)  # [C]
        except Exception:
            self.handleError(record)


# ── Factory / configure ────────────────────────────────────────────────────────

def encrypted_log_handler() -> EncryptedLogHandler | None:  # was: An, line 462 [C]
    root = log_root()
    if root is None:
        return None
    return EncryptedLogHandler(root)


def configure() -> None:  # line 465 [C]
    """Main logging setup. Called once at startup."""
    # [C] from slot 259+: env.is_debug, getLogger, setLevel, removeHandler, addFilter, addHandler
    try:
        from prominence import env  # type: ignore[import]
        is_debug: bool = env.is_debug  # type: ignore[attr-defined]
    except Exception:
        is_debug = False

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG if is_debug else logging.INFO)

    # Remove existing handlers [C]
    for h in root_logger.handlers[:]:
        root_logger.removeHandler(h)

    # Install filters [C]
    sid_filter  = SessionIdFilter()
    tb_filter   = BoundedTracebackFilter()
    fmt         = LogFormatter(_LOG_FORMAT, datefmt=_TIME_FORMAT)
    diag_filter = DiagLevelFilter()

    # Stream handler (always) [C]
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    sh.addFilter(sid_filter)
    sh.addFilter(tb_filter)
    root_logger.addHandler(sh)

    # Encrypted plog handler [C]
    enc_handler = encrypted_log_handler()
    if enc_handler is not None:
        enc_handler.setFormatter(fmt)
        enc_handler.addFilter(sid_filter)
        enc_handler.addFilter(tb_filter)
        root_logger.addHandler(enc_handler)

    _lg = logging.getLogger('prominence.logging_setup')  # [C]

    if is_debug:
        _lg.warning(
            MSG_CONFIGURED_DEBUG,  # [C]
            getattr(sys, 'frozen', False),
            sys.executable,
            '',  # [I] install_root
            log_root(),
        )
    elif _build_mode.HARDENED_RELEASE:
        _lg.warning(
            MSG_CONFIGURED_RELEASE,  # [C]
            getattr(sys, 'frozen', False),
        )
