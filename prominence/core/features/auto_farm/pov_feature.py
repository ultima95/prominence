from __future__ import annotations

import logging
import math
import struct
import threading
import time
from typing import Callable, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from prominence.core.services.write_service import WriteService

from prominence.core.memory import camera_finder, camera_math, camera_reader

_log = logging.getLogger(__name__)

LOOKING = "Looking for the camera..."
_BLOCKED = "The game did not accept the change. Try running this app as administrator."
_RETRY_S = 5.0      # pause between searches while no camera exists, e.g. on the login screen


class _Search:
    """One camera search on its own thread; it takes seconds and must not freeze the window."""

    def __init__(self, find: Callable, pid: int, thorough: bool) -> None:
        self.thorough = thorough
        self.started_at = time.monotonic()
        self.found: Optional[camera_finder.Found] = None
        self.error: Optional[Exception] = None
        self.finished_at = 0.0
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, args=(find, pid), daemon=True)
        self.thread.start()

    def _run(self, find: Callable, pid: int) -> None:
        try:
            self.found = find(pid, self.stop.is_set, self.thorough)
        except Exception as exc:
            self.error = exc
            _log.info("camera search: %s", exc)
        self.finished_at = time.monotonic()


class PovFeature:
    """POV zoom via camera projection matrix.

    FOV writes projection _11 (+224) and _22 (+244).
    Distance writes projection _33 (+264), _43 (+280) and _44 (+284).
    Does not write +80 (view matrix) or +208 (game FOV in radians).
    Restore reads +208/+212 from the game so the original view is always recoverable.
    """

    def __init__(self, find: Callable = camera_finder.find) -> None:
        self._find = find
        self._search: Optional[_Search] = None
        self._cam_slot: Optional[int] = None
        self._vtables: frozenset = frozenset()
        self.status = ""        # why nothing is happening, for the user; "" when all is well
        self.found_by = ""      # how the camera in use was found, for the diagnostics window

    def _from_game_main(self, session) -> Optional[int]:
        """Backup when the search fails: the camera pointer next to game_main."""
        game_main = session._bases.get('game_main', 0)
        if not game_main:
            return None
        try:
            return session._reader.read_ptr64(
                game_main + camera_reader.cfg(session.profile_key).cam_slot_from_gm) or None
        except Exception as exc:
            _log.warning("pov_feature: game_main resolve failed: %s", exc)
            return None

    def _is_camera(self, session, addr: Optional[int]) -> bool:
        if addr is None or camera_math.read_lens(session._reader, addr) is None:
            return False
        try:        # freed memory can still look like a camera, but its class pointer changes
            return not self._vtables or session._reader.read_ptr64(addr) in self._vtables
        except Exception:
            return False

    def _known_camera(self, session) -> Optional[int]:
        """The camera already in use, if it still exists. Never searches."""
        if not self._is_camera(session, self._cam_slot):
            self._cam_slot = None
        return self._cam_slot

    def look(self, session, thorough: bool = True) -> Optional[int]:
        """The camera, or None while it is being searched for. Call again until it is there.

        thorough=False keeps to the quick check, for looking ahead while nothing is ticked.
        """
        if self._known_camera(session) is not None:
            return self._cam_slot
        search = self._search
        if search is None or (search.finished_at and (time.monotonic() - search.finished_at > _RETRY_S
                                                      or thorough and not search.thorough)):
            search = self._search = _Search(self._find, session.pid, thorough)
            self.status = self.status or LOOKING
        if search.thread.is_alive():
            return None
        if search.found is not None:
            self._cam_slot, self._vtables, how = search.found
        elif not isinstance(search.error, camera_finder.AntiCheatActive):
            self._cam_slot, self._vtables, how = self._from_game_main(session), frozenset(), "game_main"
        if self._known_camera(session) is None:
            self.status = str(search.error or "The camera changed, looking again...")
            return None
        self.status = ""
        self.found_by = f"{how}, {search.finished_at - search.started_at:.1f} s"
        self._search = None     # the next search, if this camera disappears, starts at once
        _log.info("camera found at 0x%X (%s)", self._cam_slot, self.found_by)
        return self._cam_slot

    def disable(self, session, ws: WriteService) -> bool:
        """Restore projection scales from the game's own +208/+212 (never modified)."""
        cam_slot = self._known_camera(session)
        if cam_slot is None:
            return False
        lens = camera_math.read_lens(session._reader, cam_slot)
        if lens is None:
            _log.warning("pov_feature: disable: cam_slot 0x%X no longer valid", cam_slot)
            self._cam_slot = None
            return False
        fov_rad, aspect = lens
        x, y = camera_math.scales(fov_rad, aspect)
        try:
            ws.write_f32(cam_slot + camera_math.PROJ_X, x)
            ws.write_f32(cam_slot + camera_math.PROJ_Y, y)
            _log.debug("pov_feature: restored cam_slot=0x%X proj_x=%.4f proj_y=%.4f", cam_slot, x, y)
            return True
        except Exception as exc:
            _log.debug("pov_feature: disable write failed: %s", exc)
            return False

    def set_fov(self, session, ws: WriteService, fov_deg: float) -> bool:
        """Write projection _11/+224 and _22/+244 for the given vertical FOV in degrees.

        Does NOT write +208 (game FOV) so the restore path always works.
        """
        cam_slot = self.look(session)
        if cam_slot is None:
            return False
        lens = camera_math.read_lens(session._reader, cam_slot)
        if lens is None:
            _log.warning("pov_feature: set_fov: cam_slot 0x%X invalid, skip", cam_slot)
            return False
        _, aspect = lens
        fov_rad = math.radians(fov_deg)
        x, y = camera_math.scales(fov_rad, aspect)
        try:
            ws.write_f32(cam_slot + camera_math.PROJ_X, x)
            ws.write_f32(cam_slot + camera_math.PROJ_Y, y)
            return self._written(session, cam_slot, camera_math.PROJ_Y, y)
        except Exception as exc:
            _log.debug("pov_feature: set_fov write failed: %s", exc)
            return False

    def set_distance(self, session, ws: WriteService, distance: float = camera_math.MIN_DISTANCE) -> bool:
        """Show the view from this far behind the ship. The default restores the game's own view.

        Only the finished picture moves; the game still aims from its real camera.
        """
        restoring = distance <= camera_math.MIN_DISTANCE
        cam_slot = self._known_camera(session) if restoring else self.look(session)
        if cam_slot is None:
            return False
        distance = min(max(distance, camera_math.MIN_DISTANCE), camera_math.MAX_DISTANCE)
        try:
            near, far = struct.unpack('<2f', session._reader.read_bytes(cam_slot + camera_math.NEAR, 8))
            values = camera_math.slide(near, far, distance)
            for offset, value in zip((camera_math.PROJ_33, camera_math.PROJ_43, camera_math.PROJ_44), values):
                ws.write_f32(cam_slot + offset, value)
            return self._written(session, cam_slot, camera_math.PROJ_44, values[2])
        except Exception as exc:
            _log.debug("pov_feature: set_distance failed: %s", exc)
            return False

    def _written(self, session, cam_slot: int, offset: int, value: float) -> bool:
        """Read a value back; the write service logs failures but does not raise them."""
        ok = abs(session._reader.read_f32(cam_slot + offset) - value) <= 1e-3 * max(1.0, abs(value))
        if not ok:
            self.status = _BLOCKED
        elif self.status == _BLOCKED:
            self.status = ""
        return ok

    def camera(self, session) -> Optional[dict]:
        """The camera in use and what it draws, for display. Never searches."""
        cam_slot = self._known_camera(session)
        if cam_slot is None:
            return None
        try:
            raw = session._reader.read_bytes(cam_slot, camera_math.BLOB_SIZE)
            fov, distance = camera_math.drawn(raw)
            return {'address': cam_slot, 'found_by': self.found_by, 'fov': fov, 'distance': distance,
                    'game_fov': math.degrees(camera_math.parse_lens(raw)[0])}
        except Exception as exc:
            _log.debug("pov_feature: camera read failed: %s", exc)
            return None

    def look_again(self) -> None:
        """Forget the camera, so the next look() searches from scratch."""
        self.reset()

    def reset(self) -> None:
        """Clear state without restoring. Use when session is gone."""
        if self._search is not None:
            self._search.stop.set()
        self._search, self._cam_slot, self._vtables = None, None, frozenset()
        self.status = self.found_by = ""
