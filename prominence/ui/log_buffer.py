from __future__ import annotations

import logging
import time
from collections import deque

from PySide6.QtCore import QObject, Signal

_REPEAT_S = 5.0     # the 100 ms tick can repeat a message many times a second


class _Bridge(QObject):
    line = Signal(str)      # queued by Qt when a worker thread logs, so widgets stay on the UI thread


class LogBuffer(logging.Handler):
    """Keeps the app's recent log lines from start-up on, for the diagnostics window."""

    def __init__(self) -> None:
        super().__init__(logging.INFO)
        self.setFormatter(logging.Formatter('%(asctime)s  %(levelname)-7s  %(message)s', '%H:%M:%S'))
        self.lines: deque[str] = deque(maxlen=500)
        self._seen: dict[str, float] = {}
        self._bridge = _Bridge()
        self.line = self._bridge.line

    def install(self) -> None:
        logger = logging.getLogger('prominence')
        logger.setLevel(logging.INFO)
        logger.addHandler(self)

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message, now = record.getMessage(), time.monotonic()
            if now - self._seen.get(message, -_REPEAT_S) < _REPEAT_S:
                return
            if len(self._seen) > 500:
                self._seen.clear()
            self._seen[message] = now
            text = self.format(record)
            self.lines.append(text)
            self._bridge.line.emit(text)
        except Exception:
            pass    # logging must never break the app
