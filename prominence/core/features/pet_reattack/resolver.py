from __future__ import annotations

import logging
from typing import Optional

_log = logging.getLogger(__name__)


class PetControllerResolver:  # line 15

    def __init__(self) -> None:
        self._controller: Optional[object] = None
        self._identity: Optional[object] = None
        self._item: Optional[object] = None
        self._unreadable_reason: Optional[str] = None

    def reset(self) -> None:  # line 25
        self._controller = None
        self._identity = None
        self._item = None
        self._unreadable_reason = None

    @property
    def item(self) -> Optional[object]:  # line 33
        return self._item

    @property
    def identity(self) -> Optional[object]:  # line 37
        return self._identity

    @property
    def pet_name(self) -> Optional[str]:  # line 41
        if self._identity is None:
            return None
        return getattr(self._identity, 'name', None)  # [I]

    @property
    def has_controller(self) -> bool:  # line 45
        return self._controller is not None

    @property
    def unreadable_reason(self) -> Optional[str]:  # line 49
        return self._unreadable_reason

    def forget_controller(self) -> None:  # line 55
        self._controller = None
        self._identity = None

    def refresh_identity(self) -> None:  # line 59
        if self._controller is None:
            return
        try:
            self._identity = self._resolve_identity(self._controller)  # [I]
        except Exception as exc:
            self._unreadable_reason = str(exc)
            _log.warning("pet resolver: identity refresh failed: %s", exc)

    @property
    def controller(self) -> Optional[object]:  # line 70
        return self._controller

    def _resolve(self) -> None:  # line 85
        # resolve the active pet controller from scan / inventory [I]
        try:
            item = self._pet_item()
            if item is None:
                self._controller = None
                return
            self._item = item
            self._controller = self._find_controller(item)  # [I]
        except Exception as exc:
            self._unreadable_reason = str(exc)
            _log.warning("pet resolver: resolve failed: %s", exc)

    def _pet_item(self) -> Optional[object]:  # line 97; [I]
        return None

    def _resolve_identity(self, controller) -> Optional[object]:  # [I]
        return None

    def _find_controller(self, item) -> Optional[object]:  # [I]
        return None
