from __future__ import annotations

import logging
from typing import Callable, Optional, Protocol, runtime_checkable

from prominence.core.memory import q_a
from prominence.core.memory.q_a import WriteNotAllowed, OpenProcessWriteError, WriteError

_log = logging.getLogger(__name__)


@runtime_checkable
class WriteService(Protocol):
    def write_i32(self, address: int, value: int) -> None: ...    # line 10
    def write_f32(self, address: int, value: float) -> None: ...  # line 13
    def write_f64(self, address: int, value: float) -> None: ...  # line 16


class Win32WriteService(WriteService):
    def __init__(  # line 21
        self,
        client_key: str,
        pid_provider: Callable[[], Optional[int]],
        purpose: str,
    ) -> None:
        self._client_key = client_key
        self._pid_provider = pid_provider
        self._purpose = purpose

    @property
    def purpose(self) -> str:  # line 27
        return self._purpose

    def write_i32(self, address: int, value: int) -> None:  # line 30
        self._write(q_a.write_i32, address, value)

    def write_f64(self, address: int, value: float) -> None:  # line 33
        self._write(q_a.write_f64, address, value)

    def write_f32(self, address: int, value: float) -> None:  # line 36
        self._write(q_a.write_f32, address, value)

    def _write(self, write_fn: Callable, address: int, value) -> None:  # line 39
        pid = self._pid_provider()
        if pid is None:
            _log.debug('write %s: no pid — not attached', self._purpose)
            return

        handle = None
        try:
            handle = q_a.open_process_write(self._client_key, pid, self._purpose)
        except WriteNotAllowed as exc:
            _log.warning('write %s refused by policy: %s', self._purpose, exc)
            return
        except OpenProcessWriteError as exc:
            _log.warning('write %s: open handle failed: %s', self._purpose, exc)
            return

        try:
            write_fn(handle, address, value)
        except WriteError as exc:
            _log.warning('write %s: failed at 0x%X: %s', self._purpose, address, exc)
        finally:
            q_a.close_write_handle(handle)
