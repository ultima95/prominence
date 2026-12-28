from __future__ import annotations

import logging
import math
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from prominence.core.services.write_service import WriteService

from prominence.core.memory import camera_projection, camera_reader

_log = logging.getLogger(__name__)

COLLAPSED_PROJ_Y: float = -4.371139e-08
MIN_PROJECTION_SCALE: float = 0.001
MAX_PROJECTION_SCALE: float = 100.0
_PROOF_REL_TOLERANCE: float = 0.0001


class SavedProjection:  # line 16

    def __init__(self) -> None:
        self._proj_x: Optional[float] = None
        self._proj_y: Optional[float] = None
        self._is_proven: bool = False
        self._addr_x: Optional[int] = None
        self._addr_y: Optional[int] = None

    def configure(self, cam_slot: int, cfg) -> None:
        self._addr_x = cam_slot + cfg.proj_x
        self._addr_y = cam_slot + cfg.proj_y

    def available(self) -> bool:  # line 21
        return self._proj_x is not None and self._proj_y is not None

    def read(self, reader, cfg) -> None:  # line 24
        if self._addr_x is None or self._addr_y is None:
            return
        try:
            proj_x = reader.read_f32(self._addr_x)
            proj_y = reader.read_f32(self._addr_y)
            if self._view_plausible(proj_x):
                self._set_saved(proj_x, proj_y)
        except Exception as exc:
            _log.warning("pov_projection: could not read projection: %s", exc)

    def _view_plausible(self, view: float) -> bool:  # line 29
        return MIN_PROJECTION_SCALE <= abs(view) <= MAX_PROJECTION_SCALE

    def _saved(self) -> tuple:  # line 34
        return (self._proj_x, self._proj_y)

    def _set_saved(self, proj_x: float, proj_y: float) -> None:  # line 38
        self._proj_x = proj_x
        self._proj_y = proj_y

    def _write_pair(self, writes: WriteService, proj_x: float, proj_y: float) -> bool:  # line 43
        # write proj_x first, attempt rollback on proj_y failure
        addr_x, addr_y = self._get_pair_addresses()  # [I]
        if addr_x is None or addr_y is None:
            return False
        try:
            writes.write_f32(addr_x, proj_x)
        except Exception as exc:
            _log.warning("pov_projection: write proj_x failed: %s", exc)
            return False
        try:
            writes.write_f32(addr_y, proj_y)
        except Exception as exc:
            _log.warning("pov_projection: write proj_y failed, attempting rollback: %s", exc)
            # rollback: restore original proj_x [I]
            try:
                if self._proj_x is not None:
                    writes.write_f32(addr_x, self._proj_x)
            except Exception:
                pass
            return False
        return True

    def _get_pair_addresses(self) -> tuple[Optional[int], Optional[int]]:
        return (self._addr_x, self._addr_y)

    def collapse(self, writes: WriteService, reader, cfg) -> bool:  # line 55
        self.read(reader, cfg)
        if not self.available():
            return False
        saved_x, saved_y = self._saved()
        ok = self._write_pair(writes, saved_x, COLLAPSED_PROJ_Y)  # [I] collapsed proj_y
        _log.debug("pov_projection: camera collapsed (saved %r, %r) ok=%r", saved_x, saved_y, ok)
        return ok

    def restore(self, writes: WriteService) -> bool:  # line 81
        if not self.available():
            return False
        proj_x, proj_y = self._saved()
        return self._write_pair(writes, proj_x, proj_y)

    @property
    def is_proven(self) -> bool:  # [I]
        return self._is_proven
