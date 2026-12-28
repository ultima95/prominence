from __future__ import annotations

import logging
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from prominence.core.services.write_service import WriteService

from prominence.core.memory import camera_reader
from prominence.core.features.auto_farm.pov_projection import SavedProjection

_log = logging.getLogger(__name__)


class PovFeature:
    """POV zoom via camera projection collapse. Uses hardcoded [C] camera offsets."""

    def __init__(self) -> None:
        self._saved = SavedProjection()

    def _resolve_cam_slot(self, session) -> Optional[int]:
        game_main = session._bases.get('game_main', 0)
        if not game_main:
            _log.debug("pov_feature: game_main not in bases")
            return None
        cfg = camera_reader.cfg(session.profile_key)
        try:
            cam_slot = session._reader.read_ptr64(game_main + cfg.cam_slot_from_gm)
            return cam_slot if cam_slot else None
        except Exception as exc:
            _log.warning("pov_feature: cam_slot resolve failed: %s", exc)
            return None

    def enable(self, session, ws: WriteService) -> bool:
        cfg = camera_reader.cfg(session.profile_key)
        cam_slot = self._resolve_cam_slot(session)
        if cam_slot is None:
            return False
        self._saved.configure(cam_slot, cfg)
        ok = self._saved.collapse(ws, session._reader, cfg)
        _log.debug("pov_feature: enable ok=%s cam_slot=0x%X", ok, cam_slot)
        return ok

    def disable(self, ws: WriteService) -> bool:
        ok = self._saved.restore(ws)
        _log.debug("pov_feature: disable (restore) ok=%s", ok)
        return ok

    def set_fov(self, session, ws: WriteService, fov_deg: float) -> bool:
        cfg = camera_reader.cfg(session.profile_key)
        cam_slot = self._resolve_cam_slot(session)
        if cam_slot is None:
            return False
        try:
            ws.write_f32(cam_slot + cfg.view, fov_deg)
            return True
        except Exception as exc:
            _log.debug("pov_feature: set_fov failed: %s", exc)
            return False

    def reset(self) -> None:
        self._saved = SavedProjection()
