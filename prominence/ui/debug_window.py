from __future__ import annotations

import ctypes
import ctypes.wintypes
import logging
import struct
from typing import Optional

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QDialog, QDoubleSpinBox, QHBoxLayout, QLabel, QPlainTextEdit,
    QPushButton, QVBoxLayout, QWidget,
)

from prominence.core.process.session_manager import SessionManager

_kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)

class _MEMORY_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [
        ('BaseAddress',       ctypes.c_void_p),
        ('AllocationBase',    ctypes.c_void_p),
        ('AllocationProtect', ctypes.wintypes.DWORD),
        ('RegionSize',        ctypes.c_size_t),
        ('State',             ctypes.wintypes.DWORD),
        ('Protect',           ctypes.wintypes.DWORD),
        ('Type',              ctypes.wintypes.DWORD),
    ]

_MEM_COMMIT  = 0x1000
_PAGE_READABLE = {0x02, 0x04, 0x20, 0x40}  # READONLY, READWRITE, EXECUTE_READ, EXECUTE_READWRITE

def _scan_float(handle: int, target: float, max_hits: int = 50) -> list[int]:
    packed = struct.pack('<f', target)
    hits = []
    addr = 0
    mbi = _MEMORY_BASIC_INFORMATION()
    while len(hits) < max_hits:
        ret = _kernel32.VirtualQueryEx(
            ctypes.c_void_p(handle), ctypes.c_void_p(addr),
            ctypes.byref(mbi), ctypes.sizeof(mbi))
        if ret == 0:
            break
        protect = mbi.Protect & 0xFF
        if mbi.State == _MEM_COMMIT and protect in _PAGE_READABLE and mbi.RegionSize > 0:
            try:
                buf = (ctypes.c_char * mbi.RegionSize)()
                read = ctypes.c_size_t(0)
                ntdll = ctypes.WinDLL('ntdll')
                ntdll.NtReadVirtualMemory(
                    ctypes.c_void_p(handle), ctypes.c_void_p(mbi.BaseAddress),
                    buf, ctypes.c_size_t(mbi.RegionSize), ctypes.byref(read))
                data = bytes(buf[:read.value])
                i = 0
                while i <= len(data) - 4:
                    idx = data.find(packed, i)
                    if idx == -1:
                        break
                    hits.append(mbi.BaseAddress + idx)
                    i = idx + 4
            except Exception:
                pass
        next_addr = (mbi.BaseAddress or 0) + (mbi.RegionSize or 1)
        if next_addr <= addr:
            break
        addr = next_addr
    return hits

_log = logging.getLogger(__name__)


class _LogHandler(logging.Handler):
    def __init__(self, callback):
        super().__init__()
        self._cb = callback

    def emit(self, record):
        try:
            self._cb(self.format(record))
        except Exception:
            pass


class DebugWindow(QDialog):
    def __init__(self, session_manager: SessionManager, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Debug")
        self.resize(600, 500)
        self._sm = session_manager
        self._build_ui()
        self._install_log_handler()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._refresh_session)
        self._timer.start(500)

    def _build_ui(self):
        root = QVBoxLayout(self)

        # Session info
        self._session_label = QLabel("Session: not attached")
        self._session_label.setWordWrap(True)
        root.addWidget(self._session_label)

        # Bases info
        self._bases_label = QLabel("Bases: —")
        self._bases_label.setWordWrap(True)
        root.addWidget(self._bases_label)

        # Buttons row 1
        btn_row = QHBoxLayout()
        self._test_pov_btn = QPushButton("Test POV resolve")
        self._test_pov_btn.clicked.connect(self._test_pov)
        btn_row.addWidget(self._test_pov_btn)
        clear_btn = QPushButton("Clear log")
        clear_btn.clicked.connect(lambda: self._log_view.clear())
        btn_row.addWidget(clear_btn)
        btn_row.addStretch()
        root.addLayout(btn_row)

        # Scan row
        scan_row = QHBoxLayout()
        scan_row.addWidget(QLabel("Scan FOV float:"))
        self._scan_spin = QDoubleSpinBox()
        self._scan_spin.setRange(1.0, 360.0)
        self._scan_spin.setValue(120.0)
        self._scan_spin.setDecimals(1)
        scan_row.addWidget(self._scan_spin)
        scan_btn = QPushButton("Scan → find cam_slot + game_main")
        scan_btn.clicked.connect(self._scan_for_game_main)
        scan_row.addWidget(scan_btn)
        scan_row.addStretch()
        root.addLayout(scan_row)

        # Log view
        self._log_view = QPlainTextEdit()
        self._log_view.setReadOnly(True)
        self._log_view.setMaximumBlockCount(500)
        root.addWidget(self._log_view)

    def _install_log_handler(self):
        handler = _LogHandler(self._append_log)
        handler.setFormatter(logging.Formatter('%(levelname)s %(name)s: %(message)s'))
        handler.setLevel(logging.DEBUG)
        logging.getLogger('prominence').addHandler(handler)

    def _append_log(self, text: str):
        self._log_view.appendPlainText(text)

    def _refresh_session(self):
        s = self._sm.session
        if s is None:
            self._session_label.setText("Session: not attached")
            self._bases_label.setText("Bases: —")
            return
        self._session_label.setText(
            f"Session: pid={s.pid}  profile={s.profile_key}  "
            f"reader={'OK' if s._reader else 'None'}  "
            f"game_pack={'OK' if s._game_pack else 'None'}"
        )
        bases = getattr(s, '_bases', {})
        bases_str = '  '.join(f"{k}=0x{v:X}" for k, v in bases.items()) if bases else "(empty)"
        self._bases_label.setText(f"Bases: {bases_str}")

    def _scan_for_game_main(self):
        s = self._sm.session
        if s is None:
            self._append_log("ERROR: not attached")
            return
        from prominence.core.memory import camera_reader
        cfg = camera_reader.cfg(s.profile_key)
        fov_target = self._scan_spin.value()
        self._append_log(f"Scanning for FOV={fov_target} in pid={s.pid} ...")
        try:
            handle = s._reader._handle
            hits = _scan_float(handle, fov_target)
            self._append_log(f"Found {len(hits)} float matches for {fov_target}")
            import math
            confirmed = []
            for fov_addr in hits:
                cam_slot = fov_addr - cfg.view
                try:
                    px = s._reader.read_f32(cam_slot + cfg.proj_x)
                    py = s._reader.read_f32(cam_slot + cfg.proj_y)
                    fov2 = s._reader.read_f32(fov_addr)
                    if (math.isfinite(px) and math.isfinite(py) and
                            px != 0.0 and py != 0.0 and
                            abs(fov2 - fov_target) < 1.0):
                        self._append_log(f"  → cam_slot=0x{cam_slot:X}  fov={fov2:.1f}  proj_x={px:.4f}  proj_y={py:.4f}")
                        confirmed.append((fov_addr, cam_slot))
                except Exception:
                    pass
            self._append_log(f"cam_slot candidates: {len(confirmed)}")

            for fov_addr, cam_slot in confirmed:
                # Scan for pointer to cam_slot → address holding it = game_main + cam_slot_from_gm
                gm_candidates = _scan_float(handle, 0.0)  # rough — scan ptr
                # Better: search for 8-byte ptr = cam_slot
                packed_ptr = struct.pack('<Q', cam_slot)
                ptr_hits = []
                addr = 0
                mbi = _MEMORY_BASIC_INFORMATION()
                while len(ptr_hits) < 20:
                    ret = _kernel32.VirtualQueryEx(
                        ctypes.c_void_p(handle), ctypes.c_void_p(addr),
                        ctypes.byref(mbi), ctypes.sizeof(mbi))
                    if ret == 0: break
                    protect = mbi.Protect & 0xFF
                    if mbi.State == _MEM_COMMIT and protect in _PAGE_READABLE and mbi.RegionSize > 0:
                        try:
                            buf = (ctypes.c_char * mbi.RegionSize)()
                            read = ctypes.c_size_t(0)
                            ntdll = ctypes.WinDLL('ntdll')
                            ntdll.NtReadVirtualMemory(
                                ctypes.c_void_p(handle), ctypes.c_void_p(mbi.BaseAddress),
                                buf, ctypes.c_size_t(mbi.RegionSize), ctypes.byref(read))
                            data = bytes(buf[:read.value])
                            i = 0
                            while i <= len(data) - 8:
                                idx = data.find(packed_ptr, i)
                                if idx == -1: break
                                ptr_hits.append(mbi.BaseAddress + idx)
                                i = idx + 8
                        except Exception:
                            pass
                    next_addr = (mbi.BaseAddress or 0) + (mbi.RegionSize or 1)
                    if next_addr <= addr: break
                    addr = next_addr

                for ptr_addr in ptr_hits:
                    # ptr_addr = game_main + cam_slot_from_gm
                    game_main = ptr_addr - cfg.cam_slot_from_gm
                    self._append_log(
                        f"  CANDIDATE game_main=0x{game_main:X}  "
                        f"(ptr@0x{ptr_addr:X} → cam_slot=0x{cam_slot:X}  fov@0x{fov_addr:X})"
                    )
                    self._append_log(f"  → Add to GamePack: bases.game_main = {game_main}")
        except Exception as exc:
            self._append_log(f"SCAN EXCEPTION: {exc}")

    def _test_pov(self):
        s = self._sm.session
        if s is None:
            self._append_log("ERROR: not attached")
            return
        try:
            from prominence.core.memory import camera_reader
            cfg = camera_reader.cfg(s.profile_key)
            self._append_log(f"camera cfg: cam_slot_from_gm={cfg.cam_slot_from_gm} view={cfg.view} proj_x={cfg.proj_x} proj_y={cfg.proj_y}")
            game_main = s._bases.get('game_main', 0)
            self._append_log(f"game_main base: 0x{game_main:X}")
            if not game_main:
                self._append_log("ERROR: game_main=0 — AOB scan found nothing (GamePack patterns empty)")
                return
            cam_slot_ptr_addr = game_main + cfg.cam_slot_from_gm
            self._append_log(f"cam_slot_ptr_addr: 0x{cam_slot_ptr_addr:X}")
            cam_slot = s._reader.read_ptr64(cam_slot_ptr_addr)
            self._append_log(f"cam_slot: 0x{cam_slot:X}")
            if not cam_slot:
                self._append_log("ERROR: cam_slot=0 — pointer chain broken")
                return
            fov_addr = cam_slot + cfg.view
            self._append_log(f"FOV address: 0x{fov_addr:X}")
            fov_val = s._reader.read_f32(fov_addr)
            self._append_log(f"Current FOV value: {fov_val:.4f}")
            proj_x = s._reader.read_f32(cam_slot + cfg.proj_x)
            proj_y = s._reader.read_f32(cam_slot + cfg.proj_y)
            self._append_log(f"proj_x: {proj_x:.6f}  proj_y: {proj_y:.6f}")
        except Exception as exc:
            self._append_log(f"EXCEPTION: {exc}")
