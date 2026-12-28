from __future__ import annotations

import ctypes
import ctypes.wintypes
import logging
import struct
import threading
from typing import Optional

from PySide6.QtCore import QTimer, Signal, QObject
from PySide6.QtWidgets import (
    QDialog, QDoubleSpinBox, QHBoxLayout, QLabel, QPlainTextEdit,
    QPushButton, QVBoxLayout, QWidget,
)

from prominence.core.process.session_manager import SessionManager

_kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)

class _MEMORY_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [                                      # [C] __alignment1/__alignment2 confirmed from reader constant blob
        ('BaseAddress',       ctypes.c_void_p),
        ('AllocationBase',    ctypes.c_void_p),
        ('AllocationProtect', ctypes.wintypes.DWORD),
        ('__alignment1',      ctypes.c_long),         # [C] PartitionId / alignment padding
        ('RegionSize',        ctypes.c_size_t),
        ('State',             ctypes.wintypes.DWORD),
        ('Protect',           ctypes.wintypes.DWORD),
        ('Type',              ctypes.wintypes.DWORD),
        ('__alignment2',      ctypes.c_long),         # [C] trailing alignment to 48 bytes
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


class _Signals(QObject):
    log = Signal(str)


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
        self.resize(620, 540)
        self._sm = session_manager
        self._signals = _Signals()
        self._signals.log.connect(self._append_log)
        self._scanning = False
        self._snapshot: dict[int, float] = {}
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
        scan_row.addWidget(QLabel("Game FOV (from settings):"))
        self._scan_spin = QDoubleSpinBox()
        self._scan_spin.setRange(1.0, 360.0)
        self._scan_spin.setValue(120.0)
        self._scan_spin.setDecimals(0)
        scan_row.addWidget(self._scan_spin)
        self._scan_btn = QPushButton("Scan proj_x → game_main")
        self._scan_btn.clicked.connect(self._scan_for_game_main)
        scan_row.addWidget(self._scan_btn)
        collapsed_btn = QPushButton("Scan COLLAPSED_PROJ_Y")
        collapsed_btn.clicked.connect(self._scan_collapsed)
        scan_row.addWidget(collapsed_btn)
        snapshot_btn = QPushButton("Snapshot floats")
        snapshot_btn.clicked.connect(self._snapshot_floats)
        scan_row.addWidget(snapshot_btn)
        scan_row.addStretch()
        root.addLayout(scan_row)

        # Diff scan row with specific FOV values
        diff_row = QHBoxLayout()
        diff_row.addWidget(QLabel("Old FOV:"))
        self._old_fov_spin = QDoubleSpinBox()
        self._old_fov_spin.setRange(1.0, 360.0)
        self._old_fov_spin.setValue(60.0)
        self._old_fov_spin.setDecimals(0)
        self._old_fov_spin.setMaximumWidth(70)
        diff_row.addWidget(self._old_fov_spin)
        diff_row.addWidget(QLabel("→ New FOV:"))
        self._new_fov_spin = QDoubleSpinBox()
        self._new_fov_spin.setRange(1.0, 360.0)
        self._new_fov_spin.setValue(150.0)
        self._new_fov_spin.setDecimals(0)
        self._new_fov_spin.setMaximumWidth(70)
        diff_row.addWidget(self._new_fov_spin)
        diff_btn = QPushButton("Diff scan (exact match)")
        diff_btn.clicked.connect(self._diff_scan)
        diff_row.addWidget(diff_btn)
        diff_row.addStretch()
        root.addLayout(diff_row)

        # Find game_main from cam_slot via exe static data scan
        gm_derive_row = QHBoxLayout()
        gm_derive_row.addWidget(QLabel("cam_slot_from_gm:"))
        self._gm_offset_spin = QDoubleSpinBox()
        self._gm_offset_spin.setRange(-10000, 10000)
        self._gm_offset_spin.setValue(-240)  # skyclient_dx11 default
        self._gm_offset_spin.setDecimals(0)
        self._gm_offset_spin.setMaximumWidth(70)
        gm_derive_row.addWidget(self._gm_offset_spin)
        derive_btn = QPushButton("Find game_main from cam_slot → exe scan")
        derive_btn.setToolTip(
            "Scans exe static data (0x140000000+) for 8-byte pointer = cam_slot.\n"
            "game_main = ptr_addr - cam_slot_from_gm\n"
            "Works because ASLR is disabled (exe always at 0x140000000)."
        )
        derive_btn.clicked.connect(self._find_game_main_from_exe)
        gm_derive_row.addWidget(derive_btn)
        gm_derive_row.addStretch()
        root.addLayout(gm_derive_row)

        # Manual game_main row
        gm_row = QHBoxLayout()
        gm_row.addWidget(QLabel("game_main (hex):"))
        self._gm_input = __import__('PySide6.QtWidgets', fromlist=['QLineEdit']).QLineEdit()
        self._gm_input.setPlaceholderText("0x...")
        gm_row.addWidget(self._gm_input)
        gm_set_btn = QPushButton("Apply")
        gm_set_btn.clicked.connect(self._apply_game_main)
        gm_row.addWidget(gm_set_btn)
        gm_row.addStretch()
        root.addLayout(gm_row)

        # Direct cam_slot + FOV write row
        cs_row = QHBoxLayout()
        cs_row.addWidget(QLabel("cam_slot (hex):"))
        self._cs_input = __import__('PySide6.QtWidgets', fromlist=['QLineEdit']).QLineEdit()
        self._cs_input.setPlaceholderText("0x... (from Cheat Engine: fov_addr - 80)")
        cs_row.addWidget(self._cs_input)
        self._fov_write_spin = QDoubleSpinBox()
        self._fov_write_spin.setRange(10.0, 180.0)
        self._fov_write_spin.setValue(65.0)
        self._fov_write_spin.setDecimals(1)
        cs_row.addWidget(self._fov_write_spin)
        fov_write_btn = QPushButton("Write FOV")
        fov_write_btn.clicked.connect(self._write_fov_direct)
        cs_row.addWidget(fov_write_btn)
        fov_read_btn = QPushButton("Read FOV")
        fov_read_btn.clicked.connect(self._read_fov_direct)
        cs_row.addWidget(fov_read_btn)
        restore_py_btn = QPushButton("Restore proj_y")
        restore_py_btn.clicked.connect(self._restore_proj_y)
        cs_row.addWidget(restore_py_btn)
        root.addLayout(cs_row)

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

    def _parse_hex(self, txt: str) -> Optional[int]:
        txt = txt.strip()
        try:
            return int(txt, 16) if txt.lower().startswith('0x') else int(txt, 16)
        except ValueError:
            return None

    def _write_fov_direct(self):
        s = self._sm.session
        if s is None:
            self._append_log("ERROR: not attached")
            return
        cam_slot = self._parse_hex(self._cs_input.text())
        if cam_slot is None:
            self._append_log("ERROR: invalid cam_slot hex")
            return
        from prominence.core.memory import camera_reader
        from prominence.core.services.builders import build_camera_projection_write_service, build_pov_write_service
        cfg = camera_reader.cfg(s.profile_key)
        fov_val = self._fov_write_spin.value()
        try:
            ws = build_camera_projection_write_service(s) or build_pov_write_service(s)
            if ws is None:
                # fallback: write directly via reader handle through q_a
                from prominence.core.memory import q_a
                handle = q_a.open_process_write(s.profile_key, s.pid, 'agear_projection')
                q_a.write_f32(handle, cam_slot + cfg.view, fov_val)
                q_a.close_write_handle(handle)
            else:
                ws.write_f32(cam_slot + cfg.view, fov_val)
            self._append_log(f"Wrote FOV={fov_val}° to cam_slot=0x{cam_slot:X}+{cfg.view} (addr=0x{cam_slot+cfg.view:X})")
            # Read back to verify
            read_back = s._reader.read_f32(cam_slot + cfg.view)
            self._append_log(f"Read back: {read_back:.2f}°  {'✓ OK' if abs(read_back - fov_val) < 0.5 else '✗ MISMATCH'}")
        except Exception as exc:
            self._append_log(f"Write FOV ERROR: {exc}")

    def _read_fov_direct(self):
        s = self._sm.session
        if s is None:
            self._append_log("ERROR: not attached")
            return
        cam_slot = self._parse_hex(self._cs_input.text())
        if cam_slot is None:
            self._append_log("ERROR: invalid cam_slot hex")
            return
        from prominence.core.memory import camera_reader
        cfg = camera_reader.cfg(s.profile_key)
        try:
            fov  = s._reader.read_f32(cam_slot + cfg.view)
            px   = s._reader.read_f32(cam_slot + cfg.proj_x)
            py   = s._reader.read_f32(cam_slot + cfg.proj_y)
            self._append_log(f"cam_slot=0x{cam_slot:X}  FOV={fov:.2f}°  proj_x={px:.4f}  proj_y={py:.6f}")
        except Exception as exc:
            self._append_log(f"Read FOV ERROR: {exc}")

    def _restore_proj_y(self):
        s = self._sm.session
        if s is None:
            self._append_log("ERROR: not attached")
            return
        cam_slot = self._parse_hex(self._cs_input.text())
        if cam_slot is None:
            self._append_log("ERROR: invalid cam_slot hex")
            return
        try:
            from prominence.core.memory import q_a
            from prominence.core.services.builders import build_camera_projection_write_service, build_pov_write_service
            ws = build_camera_projection_write_service(s) or build_pov_write_service(s)
            if ws is None:
                handle = q_a.open_process_write(s.profile_key, s.pid, 'agear_projection')
                q_a.write_f32(handle, cam_slot + 244, 1.027)
                q_a.close_write_handle(handle)
            else:
                ws.write_f32(cam_slot + 244, 1.027)
            self._append_log(f"Restored proj_y=1.027 at addr=0x{cam_slot + 244:X}")
        except Exception as exc:
            self._append_log(f"Restore proj_y ERROR: {exc}")

    def _read_memory_floats(self, handle) -> dict[int, float]:
        import math

        floats = {}
        ntdll = ctypes.WinDLL('ntdll')
        addr = 0
        mbi = _MEMORY_BASIC_INFORMATION()
        while True:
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
                    ntdll.NtReadVirtualMemory(
                        ctypes.c_void_p(handle), ctypes.c_void_p(mbi.BaseAddress),
                        buf, ctypes.c_size_t(mbi.RegionSize), ctypes.byref(read))
                    data = bytes(buf[:read.value])
                    for offset in range(0, len(data) - 3, 4):
                        value = struct.unpack_from('<f', data, offset)[0]
                        if math.isfinite(value):
                            floats[(mbi.BaseAddress or 0) + offset] = value
                except Exception:
                    pass
            next_addr = (mbi.BaseAddress or 0) + (mbi.RegionSize or 1)
            if next_addr <= addr:
                break
            addr = next_addr
        return floats

    def _snapshot_floats(self):
        if self._scanning:
            self._signals.log.emit("Scan already running...")
            return
        s = self._sm.session
        if s is None:
            self._signals.log.emit("ERROR: not attached")
            return
        self._scanning = True
        threading.Thread(
            target=self._snapshot_thread,
            args=(s, self._scan_spin.value()),
            daemon=True,
        ).start()

    def _snapshot_thread(self, s, fov):
        try:
            self._snapshot = self._read_memory_floats(s._reader._handle)
            self._signals.log.emit(f"Snapshot: {len(self._snapshot)} floats captured at FOV={fov:g}")
        except Exception as exc:
            self._signals.log.emit(f"Snapshot ERROR: {exc}")
        finally:
            self._scanning = False

    def _diff_scan(self):
        if self._scanning:
            self._signals.log.emit("Scan already running...")
            return
        if not self._snapshot:
            self._signals.log.emit("ERROR: take a float snapshot first")
            return
        s = self._sm.session
        if s is None:
            self._signals.log.emit("ERROR: not attached")
            return
        old_fov = self._old_fov_spin.value()
        new_fov = self._new_fov_spin.value()
        self._scanning = True
        self._signals.log.emit(f"Diff scan: looking for {old_fov:g}→{new_fov:g} ...")
        threading.Thread(target=self._diff_scan_thread, args=(s, old_fov, new_fov), daemon=True).start()

    def _diff_scan_thread(self, s, old_fov: float, new_fov: float):
        tol = 5.0  # ±5° tolerance
        try:
            current = self._read_memory_floats(s._reader._handle)
            hits = []
            for addr, old in self._snapshot.items():
                new = current.get(addr)
                if new is None:
                    continue
                # Exact FOV match: was ~old_fov, now ~new_fov
                if abs(old - old_fov) <= tol and abs(new - new_fov) <= tol:
                    cam_slot = addr - 80
                    self._signals.log.emit(
                        f"FOV HIT  addr=0x{addr:X}  {old:.1f}→{new:.1f}°  "
                        f"cam_slot=0x{cam_slot:X}"
                    )
                    hits.append(('fov', cam_slot))
                # Projection matrix: was ~proj_x(old_fov), now ~proj_x(new_fov)
                import math
                try:
                    px_old = 1.0 / math.tan(math.radians(old_fov / 2))
                    px_new = 1.0 / math.tan(math.radians(new_fov / 2))
                    if abs(old - px_old) <= 0.05 and abs(new - px_new) <= 0.05:
                        cam_slot = addr - 224
                        self._signals.log.emit(
                            f"PROJ_X HIT  addr=0x{addr:X}  {old:.4f}→{new:.4f}  "
                            f"cam_slot=0x{cam_slot:X}"
                        )
                        hits.append(('proj_x', cam_slot))
                except Exception:
                    pass
            self._signals.log.emit(f"Diff complete: {len(hits)} hits found")
            if hits:
                self._signals.log.emit("→ paste a cam_slot into the cam_slot field and click Read FOV to verify")
        except Exception as exc:
            self._signals.log.emit(f"Diff scan ERROR: {exc}")
        finally:
            self._scanning = False

    def _find_game_main_from_exe(self):
        if self._scanning:
            self._append_log("Scan already running..."); return
        s = self._sm.session
        if s is None:
            self._append_log("ERROR: not attached"); return
        cam_slot = self._parse_hex(self._cs_input.text())
        if cam_slot is None:
            self._append_log("ERROR: enter cam_slot first (from diff scan results)"); return
        offset = int(self._gm_offset_spin.value())
        self._scanning = True
        self._append_log(
            f"Scanning exe static data (0x140000000+) for ptr=0x{cam_slot:X} ..."
        )
        threading.Thread(
            target=self._find_gm_thread, args=(s, cam_slot, offset), daemon=True
        ).start()

    def _find_gm_thread(self, s, cam_slot: int, cam_slot_from_gm: int):
        """Scan exe image at 0x140000000 for 8-byte pointer = cam_slot → derive game_main."""
        import math
        try:
            handle = s._reader._handle
            ntdll = ctypes.WinDLL('ntdll')
            packed_ptr = struct.pack('<Q', cam_slot)
            exe_base = 0x140000000
            # Scan up to 256 MB from exe base (covers most exe sizes)
            scan_limit = exe_base + 0x10000000

            addr = exe_base
            mbi = _MEMORY_BASIC_INFORMATION()
            found = []
            while addr < scan_limit and len(found) < 20:
                ret = _kernel32.VirtualQueryEx(
                    ctypes.c_void_p(handle), ctypes.c_void_p(addr),
                    ctypes.byref(mbi), ctypes.sizeof(mbi))
                if ret == 0:
                    break
                base = mbi.BaseAddress or 0
                size = mbi.RegionSize or 0
                protect = mbi.Protect & 0xFF
                # Scan committed readable pages in exe range
                if (mbi.State == 0x1000 and protect in _PAGE_READABLE
                        and base >= exe_base and base < scan_limit and size > 0):
                    try:
                        buf = (ctypes.c_ubyte * size)()
                        rsz = ctypes.c_size_t(0)
                        ntdll.NtReadVirtualMemory(
                            ctypes.c_void_p(handle), ctypes.c_void_p(base),
                            buf, ctypes.c_size_t(size), ctypes.byref(rsz))
                        data = bytes(bytearray(buf[:rsz.value]))
                        i = 0
                        while i <= len(data) - 8:
                            idx = data.find(packed_ptr, i)
                            if idx == -1:
                                break
                            ptr_addr = base + idx
                            # game_main = ptr_addr - cam_slot_from_gm
                            game_main = ptr_addr - cam_slot_from_gm
                            self._log_t(
                                f"  ptr@0x{ptr_addr:X} (exe+0x{ptr_addr-exe_base:X})  "
                                f"→ game_main=0x{game_main:X}"
                            )
                            found.append(game_main)
                            i = idx + 8
                    except Exception:
                        pass
                next_addr = base + size
                if next_addr <= addr:
                    break
                addr = next_addr

            if found:
                self._log_t(
                    f"Found {len(found)} game_main candidate(s). "
                    f"Paste the most plausible into the game_main field + Apply, "
                    f"then click 'Test POV resolve'."
                )
                # Store first candidate into session bases automatically
                s._bases['game_main'] = found[0]
                self._log_t(
                    f"Auto-applied game_main=0x{found[0]:X} to session._bases. "
                    f"Click 'Test POV resolve' now."
                )
            else:
                self._log_t(
                    "No pointer to cam_slot found in exe static data. "
                    "Try a different cam_slot candidate, or the pointer is in a DLL."
                )
        except Exception as exc:
            self._log_t(f"EXCEPTION: {exc}")
        finally:
            self._scanning = False
            self._log_t("--- exe scan complete ---")

    def _apply_game_main(self):
        s = self._sm.session
        if s is None:
            self._append_log("ERROR: not attached")
            return
        txt = self._gm_input.text().strip()
        try:
            val = int(txt, 16) if txt.startswith('0x') or txt.startswith('0X') else int(txt)
            s._bases['game_main'] = val
            self._append_log(f"game_main set to 0x{val:X} — click 'Test POV resolve' to verify")
        except ValueError:
            self._append_log(f"ERROR: invalid hex value '{txt}'")

    def _scan_collapsed(self):
        if self._scanning:
            self._append_log("Scan already running..."); return
        s = self._sm.session
        if s is None:
            self._append_log("ERROR: not attached"); return
        self._scanning = True
        self._append_log("Scanning for COLLAPSED_PROJ_Y = -4.371139e-08 ...")
        from prominence.core.memory import camera_reader
        cfg = camera_reader.cfg(s.profile_key)
        t = threading.Thread(target=self._scan_collapsed_thread, args=(s, cfg), daemon=True)
        t.start()

    def _scan_collapsed_thread(self, s, cfg):
        import math, struct as st
        try:
            target = -4.371139e-08
            packed = st.pack('<f', target)
            handle = s._reader._handle
            ntdll = ctypes.WinDLL('ntdll')
            addr = 0
            mbi = _MEMORY_BASIC_INFORMATION()
            hits = []
            while len(hits) < 20:
                ret = _kernel32.VirtualQueryEx(ctypes.c_void_p(handle), ctypes.c_void_p(addr),
                                               ctypes.byref(mbi), ctypes.sizeof(mbi))
                if ret == 0: break
                protect = mbi.Protect & 0xFF
                if mbi.State == _MEM_COMMIT and protect in _PAGE_READABLE and mbi.RegionSize > 0:
                    try:
                        buf = (ctypes.c_char * mbi.RegionSize)()
                        rsz = ctypes.c_size_t(0)
                        ntdll.NtReadVirtualMemory(ctypes.c_void_p(handle), ctypes.c_void_p(mbi.BaseAddress),
                                                  buf, ctypes.c_size_t(mbi.RegionSize), ctypes.byref(rsz))
                        data = bytes(buf[:rsz.value])
                        i = 0
                        while i <= len(data) - 4:
                            idx = data.find(packed, i)
                            if idx == -1: break
                            py_addr = (mbi.BaseAddress or 0) + idx
                            cam_slot = py_addr - cfg.proj_y
                            if cam_slot > 0x10000:
                                try:
                                    fov = s._reader.read_f32(cam_slot + cfg.view)
                                    px  = s._reader.read_f32(cam_slot + cfg.proj_x)
                                    if 10.0 < fov < 180.0:
                                        self._log_t(f"  FOUND cam_slot=0x{cam_slot:X}  fov={fov:.1f}°  proj_x={px:.4f}  proj_y@0x{py_addr:X}")
                                        hits.append(cam_slot)
                                        game_main = None
                                        # try to derive game_main by scanning for ptr to cam_slot
                                        packed_ptr = st.pack('<Q', cam_slot)
                                        a2, m2 = 0, _MEMORY_BASIC_INFORMATION()
                                        while True:
                                            r2 = _kernel32.VirtualQueryEx(ctypes.c_void_p(handle), ctypes.c_void_p(a2),
                                                                           ctypes.byref(m2), ctypes.sizeof(m2))
                                            if r2 == 0: break
                                            p2 = m2.Protect & 0xFF
                                            if m2.State == _MEM_COMMIT and p2 in _PAGE_READABLE and m2.RegionSize > 0:
                                                try:
                                                    b2 = (ctypes.c_char * m2.RegionSize)()
                                                    r2s = ctypes.c_size_t(0)
                                                    ntdll.NtReadVirtualMemory(ctypes.c_void_p(handle), ctypes.c_void_p(m2.BaseAddress),
                                                                              b2, ctypes.c_size_t(m2.RegionSize), ctypes.byref(r2s))
                                                    d2 = bytes(b2[:r2s.value])
                                                    j = 0
                                                    while j <= len(d2) - 8:
                                                        k = d2.find(packed_ptr, j)
                                                        if k == -1: break
                                                        ptr_addr = (m2.BaseAddress or 0) + k
                                                        gm = ptr_addr - cfg.cam_slot_from_gm
                                                        self._log_t(f"  *** game_main=0x{gm:X} *** (ptr@0x{ptr_addr:X})")
                                                        self._log_t(f"  → paste 0x{gm:X} into game_main field + Apply")
                                                        j = k + 8
                                                except Exception: pass
                                            na = (m2.BaseAddress or 0) + (m2.RegionSize or 1)
                                            if na <= a2: break
                                            a2 = na
                                except Exception: pass
                            i = idx + 4
                    except Exception: pass
                na = (mbi.BaseAddress or 0) + (mbi.RegionSize or 1)
                if na <= addr: break
                addr = na
            if not hits:
                self._log_t("No COLLAPSED_PROJ_Y found — original Prominence POV was never activated on this machine")
                self._log_t("Tip: run original Prominence, enable POV briefly, then re-scan")
        except Exception as exc:
            self._log_t(f"EXCEPTION: {exc}")
        finally:
            self._scanning = False
            self._signals.log.emit("--- collapsed scan complete ---")

    def _scan_for_game_main(self):
        if self._scanning:
            self._append_log("Scan already running...")
            return
        import math
        s = self._sm.session
        if s is None:
            self._append_log("ERROR: not attached")
            return
        from prominence.core.memory import camera_reader
        cfg = camera_reader.cfg(s.profile_key)
        fov_deg = self._scan_spin.value()
        self._scanning = True
        self._scan_btn.setEnabled(False)
        self._scan_btn.setText("Scanning... (wait)")
        t = threading.Thread(target=self._scan_thread, args=(s, cfg, fov_deg), daemon=True)
        t.start()

    def _scan_thread(self, s, cfg, fov_deg):
        try:
            self._do_scan(s, cfg, fov_deg)
        finally:
            self._scanning = False
            self._signals.log.emit("--- scan complete ---")
            # re-enable button via signal
            from PySide6.QtCore import QMetaObject, Qt
            QMetaObject.invokeMethod(self._scan_btn, "setText", Qt.QueuedConnection,
                                     __import__('PySide6.QtCore', fromlist=['Q_ARG']).Q_ARG(str, "Scan proj_x → game_main"))
            QMetaObject.invokeMethod(self._scan_btn, "setEnabled", Qt.QueuedConnection,
                                     __import__('PySide6.QtCore', fromlist=['Q_ARG']).Q_ARG(bool, True))

    def _log_t(self, msg: str):
        self._signals.log.emit(msg)

    def _do_scan(self, s, cfg, fov_deg):
        import math

        # Compute expected proj_x from horizontal FOV
        half_rad = math.radians(fov_deg / 2.0)
        expected_proj_x = 1.0 / math.tan(half_rad)
        tol = 0.005
        self._log_t(
            f"Scanning for proj_x={expected_proj_x:.4f} ± {tol} "
            f"(derived from {fov_deg}° horizontal FOV) in pid={s.pid} ..."
        )
        try:
            handle = s._reader._handle
            ntdll = ctypes.WinDLL('ntdll')
            confirmed = []
            addr = 0
            mbi = _MEMORY_BASIC_INFORMATION()
            total_regions = 0
            while len(confirmed) < 30:
                ret = _kernel32.VirtualQueryEx(
                    ctypes.c_void_p(handle), ctypes.c_void_p(addr),
                    ctypes.byref(mbi), ctypes.sizeof(mbi))
                if ret == 0:
                    break
                protect = mbi.Protect & 0xFF
                if mbi.State == _MEM_COMMIT and protect in _PAGE_READABLE and mbi.RegionSize > 0:
                    total_regions += 1
                    try:
                        buf = (ctypes.c_char * mbi.RegionSize)()
                        read_sz = ctypes.c_size_t(0)
                        ntdll.NtReadVirtualMemory(
                            ctypes.c_void_p(handle), ctypes.c_void_p(mbi.BaseAddress),
                            buf, ctypes.c_size_t(mbi.RegionSize), ctypes.byref(read_sz))
                        data = bytes(buf[:read_sz.value])
                        for i in range(0, len(data) - 4, 4):
                            val = struct.unpack_from('<f', data, i)[0]
                            if not math.isfinite(val):
                                continue
                            if abs(val - expected_proj_x) <= tol:
                                px_addr = (mbi.BaseAddress or 0) + i
                                # px_addr = cam_slot + proj_x_offset
                                cam_slot = px_addr - cfg.proj_x
                                if cam_slot < 0x10000:
                                    continue  # too low — not a valid heap address
                                try:
                                    fov_val = s._reader.read_f32(cam_slot + cfg.view)
                                    py_val  = s._reader.read_f32(cam_slot + cfg.proj_y)
                                    if (20.0 < fov_val < 180.0 and
                                            math.isfinite(py_val) and 0.001 < abs(py_val) < 100.0):
                                        self._log_t(
                                            f"  cam_slot=0x{cam_slot:X}  "
                                            f"fov={fov_val:.1f}°  proj_x={val:.4f}  proj_y={py_val:.4f}"
                                        )
                                        confirmed.append(cam_slot)
                                except Exception:
                                    pass
                    except Exception:
                        pass
                next_addr = (mbi.BaseAddress or 0) + (mbi.RegionSize or 1)
                if next_addr <= addr:
                    break
                addr = next_addr

            self._log_t(f"cam_slot candidates: {len(confirmed)} (scanned {total_regions} regions)")

            # Phase 2: for each cam_slot, scan memory for 8-byte pointer to it
            for cam_slot in confirmed:
                self._log_t(f"Searching for pointer to cam_slot=0x{cam_slot:X} ...")
                packed_ptr = struct.pack('<Q', cam_slot)
                addr2 = 0
                mbi2 = _MEMORY_BASIC_INFORMATION()
                ptr_hits = []
                while len(ptr_hits) < 10:
                    ret = _kernel32.VirtualQueryEx(
                        ctypes.c_void_p(handle), ctypes.c_void_p(addr2),
                        ctypes.byref(mbi2), ctypes.sizeof(mbi2))
                    if ret == 0:
                        break
                    protect2 = mbi2.Protect & 0xFF
                    if mbi2.State == _MEM_COMMIT and protect2 in _PAGE_READABLE and mbi2.RegionSize > 0:
                        try:
                            buf2 = (ctypes.c_char * mbi2.RegionSize)()
                            rsz2 = ctypes.c_size_t(0)
                            ntdll.NtReadVirtualMemory(
                                ctypes.c_void_p(handle), ctypes.c_void_p(mbi2.BaseAddress),
                                buf2, ctypes.c_size_t(mbi2.RegionSize), ctypes.byref(rsz2))
                            data2 = bytes(buf2[:rsz2.value])
                            i2 = 0
                            while i2 <= len(data2) - 8:
                                idx2 = data2.find(packed_ptr, i2)
                                if idx2 == -1:
                                    break
                                ptr_hits.append((mbi2.BaseAddress or 0) + idx2)
                                i2 = idx2 + 8
                        except Exception:
                            pass
                    na = (mbi2.BaseAddress or 0) + (mbi2.RegionSize or 1)
                    if na <= addr2:
                        break
                    addr2 = na

                for ptr_addr in ptr_hits:
                    game_main = ptr_addr - cfg.cam_slot_from_gm
                    self._log_t(
                        f"  *** CANDIDATE game_main=0x{game_main:X} ***  "
                        f"(ptr@0x{ptr_addr:X} → cam_slot=0x{cam_slot:X})"
                    )
                    self._log_t(f"  → paste 0x{game_main:X} into the manual field above and click Apply")
        except Exception as exc:
            self._log_t(f"SCAN EXCEPTION: {exc}")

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
