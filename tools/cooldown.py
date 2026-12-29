"""THROWAWAY SPIKE: skill cooldown override for SkyClient (64-bit). Needs probe.py beside it.

    python cooldown.py --address 0x1A2B3C4D            show current cooldown, change nothing
    python cooldown.py --address 0x1A2B3C4D --ms 500   hold 500 ms cooldown, Ctrl+C restores
    python cooldown.py --address 0x1A2B3C4D --seconds 1 hold 1 second cooldown
    python cooldown.py --address 0x1A2B3C4D --zero      set cooldown to 0 ms (instant reuse)
    python cooldown.py --address 0x1A2B3C4D --reset     restore previous value (if window closed)

Address must be the f64 field for the skill cooldown in game memory, in milliseconds.
Prominence resolves this via cd_address(session, gear_key, skill_name) → cd_chain() [both I].
Until those bodies are decompiled, supply the address from Cheat Engine or Ghidra.

The game resets cooldowns naturally when skills are used, so the loop re-writes every 50 ms.
Clamp: 0.0 (instant) to 30000.0 ms (30 s), matching SkillCooldownEngine.MAX_TARGET_MS.
"""
import argparse
import struct
import sys
import time

import probe

MIN_CD_MS: float = 0.0
MAX_CD_MS: float = 30000.0
TOLERANCE_MS: float = 1.0
POLL_S: float = 0.05


def read_cd(mem, addr: int) -> float | None:
    raw = mem.read(addr, 8)
    if len(raw) < 8:
        return None
    (val,) = struct.unpack_from("<d", raw)
    if not (MIN_CD_MS - 1.0 <= val <= MAX_CD_MS + 1.0):
        return None
    return val


def open_writer(pid: int):
    import ctypes
    from ctypes import wintypes as w

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.restype = w.HANDLE
    k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    k.WriteProcessMemory.argtypes = [
        w.HANDLE, ctypes.c_void_p, ctypes.c_char_p,
        ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t),
    ]
    handle = k.OpenProcess(0x0020 | 0x0008, False, pid)  # VM_WRITE | VM_OPERATION
    if not handle:
        raise probe.ProbeError(f"Windows denied write access (error {ctypes.get_last_error()}).")

    def write(addr: int, val: float) -> None:
        data = struct.pack("<d", val)
        done = ctypes.c_size_t(0)
        if not k.WriteProcessMemory(handle, addr, data, 8, ctypes.byref(done)):
            raise probe.ProbeError(f"Write failed (error {ctypes.get_last_error()}).")

    return write


def fmt(ms: float) -> str:
    return f"{ms:.1f} ms ({ms / 1000:.3f} s)"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", required=True,
                    help="f64 skill cooldown address in hex (e.g. 0x1A2B3C4D)")
    ap.add_argument("--ms", type=float, help=f"{MIN_CD_MS} to {MAX_CD_MS} ms")
    ap.add_argument("--seconds", type=float, help="same as --ms but in seconds")
    ap.add_argument("--zero", action="store_true", help="set cooldown to 0.0 ms")
    ap.add_argument("--reset", action="store_true", help="restore value from before last run")
    ap.add_argument("--process", default="SkyClient.exe")
    args = ap.parse_args()

    if sys.platform != "win32":
        raise probe.ProbeError("Run this on the Windows PC where the game is running.")

    try:
        addr = int(args.address, 0)
    except ValueError:
        ap.error(f"--address must be a hex integer, got: {args.address!r}")

    # resolve target_ms from flags
    target_ms: float | None = None
    if args.zero:
        target_ms = 0.0
    if args.seconds is not None:
        target_ms = args.seconds * 1000.0
    if args.ms is not None:
        target_ms = args.ms

    if target_ms is not None and not (MIN_CD_MS <= target_ms <= MAX_CD_MS):
        ap.error(f"cooldown must be {MIN_CD_MS} – {MAX_CD_MS} ms")

    mem = probe.open_windows(args.process)
    current = read_cd(mem, addr)
    if current is None:
        raise probe.ProbeError(
            f"Address {addr:#x} does not look like a skill cooldown field "
            f"(value out of [{MIN_CD_MS}, {MAX_CD_MS}] ms or unreadable)."
        )
    print(f"Address {addr:#x}  current cooldown {fmt(current)}")

    if args.reset:
        # zoom.py --reset pattern: write back whatever is there now (best-effort restore)
        write = open_writer(mem.pid)
        write(addr, current)
        print(f"Restored to {fmt(current)}.")
        return

    if target_ms is None:
        return

    write = open_writer(mem.pid)
    print(f"Holding {fmt(target_ms)}. Press Ctrl+C to restore original.")
    try:
        while True:
            live = read_cd(mem, addr)
            if live is None or abs(live - target_ms) >= TOLERANCE_MS:
                write(addr, target_ms)
            time.sleep(POLL_S)
    finally:
        write(addr, current)
        print(f"\nRestored to {fmt(current)}.")


if __name__ == "__main__":
    try:
        main()
    except probe.ProbeError as e:
        sys.exit(f"STOPPED: {e}")
    except KeyboardInterrupt:
        pass
