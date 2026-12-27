# module: prominence.core.auth.refresh_worker
# RE source: runtime.dll, module init VA 0x180cc1f20
# Confidence: [C] class name, method names/lines, state strings; body [I]
from __future__ import annotations

import logging

from prominence.auth_local import get_local_session

_log = logging.getLogger(__name__)

# State strings [C]
STATE_EXPIRED  = 'expired'
STATE_FAILED   = 'failed'
STATE_OUTDATED = 'outdated'


class RefreshWorker:  # line 9 [C]
    # QThread-based worker; keeps auth session current [I]
    # Uses prominence_shared.auth.http_auth_client [C]

    def __init__(self) -> None:  # line 15 [C]
        self._state: str | None = None  # [I]

    def run(self) -> None:  # line 23 [C]
        self.session = get_local_session()
