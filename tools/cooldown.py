"""THROWAWAY SPIKE: skill cooldown override for SkyClient (64-bit). Needs probe.py beside it.

    python cooldown.py --address 0x1A2B3C4D            show current cooldown, change nothing
    python cooldown.py --address 0x1A2B3C4D --ms 500   hold 500 ms cooldown, Ctrl+C restores
    python cooldown.py --address 0x1A2B3C4D --seconds 1 hold 1 second cooldown
    python cooldown.py --address 0x1A2B3C4D --zero      set cooldown to 0 ms (instant reuse)
    python cooldown.py --address 0x1A2B3C4D --reset     restore previous value (if window closed)

    -- Finding the address by skill name (fastest) --

    python cooldown.py --find --skill "HP Recovery"
    python cooldown.py --find --skill "HP Recovery" --cooldown 30    # filter by known CD (seconds)

    Scans game memory for the skill name string (UTF-16LE + UTF-8), then checks nearby bytes for
    cooldown-shaped f64 values. Instant — no timing, no skill activation needed.

    -- Finding the address by value change (fallback) --

    python cooldown.py --find

    Runs a continuous background watcher. No timing required:
        1. python cooldown.py --find   (leave this running)
        2. Switch to game, use ONE skill, switch back
        3. Script auto-detects the cooldown jump and prints the address

    How it works:
        Phase 1 — initial heap snapshot: records every f64 in [500, 30000] ms.
        Phase 2 — watch loop (500 ms poll): detects addresses that jump UP (skill used).
        Phase 3 — confirm: watches those addresses tick DOWN over several polls.
        When confirmed, prints the address and exits.

The game resets cooldowns naturally when skills are used, so the loop re-writes every 50 ms.
Clamp: 0.0 (instant) to 30000.0 ms (30 s), matching SkillCooldownEngine.MAX_TARGET_MS.
"""
import argparse
import struct
import sys
import time

import probe

MIN_CD_MS: float = 0.0
MAX_CD_WRITE_MS: float = 30000.0   # write cap — matches SkillCooldownEngine.MAX_TARGET_MS
MAX_CD_READ_MS: float = 600000.0   # scan/read range — matches skill_cooldown_reader MAX_SANE_MS (10 min)
MAX_CD_MS = MAX_CD_WRITE_MS        # alias for --address mode validation
TOLERANCE_MS: float = 1.0
POLL_S: float = 0.05
SCAN_MIN: float = 500.0    # ignore sub-500 ms — too noisy
FIND_POLL_S: float = 0.5   # scan interval during --find watch loop
CONFIRM_POLLS: int = 4     # number of decreasing polls to confirm a cooldown


# ---------------------------------------------------------------------------
# memory helpers
# ---------------------------------------------------------------------------

def read_f64(mem, addr: int) -> float | None:
    raw = mem.read(addr, 8)
    if len(raw) < 8:
        return None
    (val,) = struct.unpack_from("<d", raw)
    return val


def read_cd(mem, addr: int) -> float | None:
    val = read_f64(mem, addr)
    if val is None or not (MIN_CD_MS - 1.0 <= val <= MAX_CD_READ_MS + 1.0):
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
    handle = k.OpenProcess(0x0020 | 0x0008, False, pid)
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


# ---------------------------------------------------------------------------
# heap scanner
# ---------------------------------------------------------------------------

def heap_map(mem) -> list[tuple[int, int]]:
    """Return list of (base, end) for all writable heap regions."""
    return [(base, base + size) for base, size in mem.heap_regions()]


def in_heap(addr: int, regions: list[tuple[int, int]]) -> bool:
    return any(base <= addr < end for base, end in regions)


def scan_heap(mem) -> dict[int, float]:
    """Return {addr: value} for all f64 in [SCAN_MIN, MAX_CD_READ_MS] found in heap."""
    hits: dict[int, float] = {}
    for base, size in mem.heap_regions():
        blob = mem.read(base, size)
        for off in range(0, len(blob) - 7, 8):
            (val,) = struct.unpack_from("<d", blob, off)
            if SCAN_MIN <= val <= MAX_CD_READ_MS:
                hits[base + off] = val
    return hits


# ---------------------------------------------------------------------------
# --find --skill: find by skill name in memory
# ---------------------------------------------------------------------------

SEARCH_RADIUS: int = 1024   # bytes to scan on each side of a name hit
CD_SCAN_MIN: float = 100.0  # wider range when filtering by name


def _vn_cp1258_combining(name: str) -> bytes:
    """Encode Vietnamese Unicode to cp1258 combining form.

    Vietnamese games store tones as combining bytes that follow the base vowel:
      sắc=0xEC, huyền=0xCC, hỏi=0xD2, ngã=0xDE, nặng=0xF2
    Base vowels (â, ê, ô, ă, ơ, ư) stay precomposed as single cp1258 bytes.
    Example: á→[0x61,0xEC], ấ→[0xE2,0xEC], ộ→[0xF4,0xF2]
    Python's codec gives precomposed (á→0xE1) which never matches.

    Collects all combining marks per starter before processing — required because
    NFD canonical ordering puts dot-below (CCC=220) before circumflex (CCC=230),
    so a naive sequential scan would fire the tone before the base vowel is shaped.
    """
    import unicodedata

    TONE = {
        '\u0300': 0xCC,  # grave  → huyền
        '\u0301': 0xEC,  # acute  → sắc
        '\u0303': 0xDE,  # tilde  → ngã
        '\u0309': 0xD2,  # hook ↑ → hỏi
        '\u0323': 0xF2,  # dot ↓  → nặng
    }
    NON_TONE = {'\u0302', '\u0306', '\u031B'}  # circumflex, breve, horn — shape base vowel

    # Group NFD characters into (starter, [combining...]) runs
    runs: list[tuple[str, list[str]]] = []
    for ch in unicodedata.normalize('NFD', name):
        if unicodedata.combining(ch) == 0:
            runs.append((ch, []))
        elif runs:
            runs[-1][1].append(ch)

    out = bytearray()
    for base_ch, combinings in runs:
        # Apply all non-tone mods first to build the correct base vowel
        base = base_ch
        for mod in combinings:
            if mod in NON_TONE:
                nfc = unicodedata.normalize('NFC', base + mod)
                if len(nfc) == 1:
                    base = nfc

        # Emit base as cp1258 byte(s)
        cp = ord(base)
        if cp < 0x80:
            out.append(cp)
        else:
            try:
                out.extend(base.encode('cp1258'))
            except UnicodeEncodeError:
                out.append(0x3F)

        # Emit tone combining marks
        for mod in combinings:
            if mod in TONE:
                out.append(TONE[mod])

    return bytes(out)


def _name_patterns(name: str) -> list[tuple[str, bytes]]:
    """Return (label, bytes) for all encodings to try for a Vietnamese skill name."""
    patterns: list[tuple[str, bytes]] = []

    for enc in ("utf-16-le", "utf-8"):
        try:
            patterns.append((enc, name.encode(enc)))
        except UnicodeEncodeError:
            pass

    # cp1258 combining form — the form Vietnamese games actually use in memory
    comb = _vn_cp1258_combining(name)
    if comb:
        patterns.append(("cp1258-combining", comb))

    # cp1258 direct (precomposed) — unlikely to match but try as fallback
    try:
        direct = name.encode("cp1258")
        if direct != comb:
            patterns.append(("cp1258-direct", direct))
    except (UnicodeEncodeError, LookupError):
        pass

    # Strip diacritics → plain ASCII (some engines store unaccented names)
    import unicodedata
    plain = "".join(
        c for c in unicodedata.normalize("NFD", name)
        if unicodedata.category(c) != "Mn"
    )
    if plain != name:
        patterns.append(("ascii-stripped", plain.encode("ascii", "replace")))

    return patterns


def search_name_bytes(mem, name: str) -> list[int]:
    """Return all addresses in game memory where skill name appears (multiple encodings)."""
    patterns = _name_patterns(name)
    hits: list[int] = []
    for base, size in mem.heap_regions():
        blob = mem.read(base, size)
        for _label, pat in patterns:
            if len(pat) < 2:
                continue
            off = 0
            while True:
                idx = blob.find(pat, off)
                if idx < 0:
                    break
                addr = base + idx
                if addr not in hits:
                    hits.append(addr)
                off = idx + 1
    return hits


def find_by_name(mem, skill_name: str, expected_cd_s: float | None) -> None:
    print(f"Searching game memory for skill name: {skill_name!r}")
    patterns = _name_patterns(skill_name)
    print(f"  Trying encodings: {[lbl for lbl, _ in patterns]}")

    # collect writable heap map once — only writable addresses are valid write targets
    writable = heap_map(mem)

    # search per encoding so we can report which worked
    hits: list[int] = []
    for label, pat in patterns:
        if len(pat) < 2:
            continue
        enc_hits: list[int] = []
        for base, size in mem.heap_regions():
            blob = mem.read(base, size)
            off = 0
            while True:
                idx = blob.find(pat, off)
                if idx < 0:
                    break
                addr = base + idx
                if addr not in hits:
                    enc_hits.append(addr)
                    hits.append(addr)
                off = idx + 1
        if enc_hits:
            print(f"  [{label}] found {len(enc_hits)} hit(s)")

    if not hits:
        print("  Name not found in game memory.")
        print("  Tip: verify exact in-game spelling (copy-paste from chat/tooltip if possible).")
        print("       Script tries utf-16-le, utf-8, cp1258-combining, and ascii-stripped.")
        return

    print(f"  Total {len(hits)} hit(s). Scanning ±{SEARCH_RADIUS} bytes for f64 cooldowns…")
    print(f"  (Scan range: {CD_SCAN_MIN:.0f} ms – {MAX_CD_READ_MS / 1000:.0f} s, writable heap only)")

    # collect f64 candidates near each name hit — ONLY in writable heap regions
    candidates: dict[int, float] = {}
    for name_addr in hits:
        scan_start = max(0, name_addr - SEARCH_RADIUS) & ~7  # 8-byte aligned
        blob = mem.read(scan_start, SEARCH_RADIUS * 2 + 8)
        for off in range(0, len(blob) - 7, 8):
            (val,) = struct.unpack_from("<d", blob, off)
            if CD_SCAN_MIN <= val <= MAX_CD_READ_MS:
                addr = scan_start + off
                if in_heap(addr, writable):   # only suggest addresses we can write
                    candidates[addr] = val

    if not candidates:
        print("  No writable cooldown-shaped f64 found near the name.")
        print("  The name string may be in a static/definition struct; the runtime counter is elsewhere.")
        print("  Try: python cooldown.py --find   (value-change watcher, no name needed)")
        return

    # filter by expected cooldown if provided
    if expected_cd_s is not None:
        expected_ms = expected_cd_s * 1000.0
        tolerance = expected_ms * 0.15  # ±15 %
        filtered = {a: v for a, v in candidates.items()
                    if abs(v - expected_ms) <= tolerance}
        if filtered:
            candidates = filtered
            print(f"  Filtered to {len(candidates)} candidate(s) near {expected_cd_s:.0f}s cooldown.")
        else:
            print(f"  Warning: no candidate within ±15% of {expected_cd_s:.0f}s — showing all.")

    # print results
    print(f"\n{'Address':>18}  {'Value':>14}  {'Distance from name'}")
    print("-" * 60)
    # sort by proximity to nearest name hit for readability
    def dist_to_nearest(addr: int) -> int:
        return min(abs(addr - h) for h in hits)

    for addr, val in sorted(candidates.items(), key=lambda x: dist_to_nearest(x[0])):
        dist = dist_to_nearest(addr)
        print(f"  {addr:#018x}  {fmt(val):>14}  +{dist} bytes")

    print(f"\nBest guess: address closest to name hit.")
    best = min(candidates, key=dist_to_nearest)
    print(f"  python cooldown.py --address {best:#x} --zero")


# ---------------------------------------------------------------------------
# --find: continuous watcher
# ---------------------------------------------------------------------------

def do_find(mem) -> None:
    print("Phase 1 — taking initial heap snapshot…")
    snapshot = scan_heap(mem)
    print(f"  {len(snapshot):,} candidates captured.")
    print()
    print("Phase 2 — watching for cooldown jump. Use a skill in game now.")
    print("  (No need to switch windows at exact moment — script watches continuously)")
    print("  Ctrl+C to abort.\n")

    # candidates that jumped up: addr → peak value at time of jump
    jumped: dict[int, float] = {}
    # confirmation tracker: addr → list of (val, timestamp) after jump
    confirming: dict[int, list[tuple[float, float]]] = {}

    while True:
        time.sleep(FIND_POLL_S)
        now = time.monotonic()

        # --- Phase 2: detect jump-up events ---
        if not jumped:
            new_jumps: dict[int, float] = {}
            for addr, old_val in snapshot.items():
                new_val = read_f64(mem, addr)
                if new_val is None:
                    continue
                # jumped UP by >1 s AND still in cooldown range
                if new_val > old_val + 1000.0 and SCAN_MIN <= new_val <= MAX_CD_READ_MS:
                    new_jumps[addr] = new_val

            if new_jumps:
                jumped = new_jumps
                confirming = {a: [(v, now)] for a, v in jumped.items()}
                print(f"  Detected {len(jumped)} candidate(s) that jumped. Confirming…")
            else:
                # update snapshot for addresses that changed (non-skill noise)
                for addr in list(snapshot):
                    v = read_f64(mem, addr)
                    if v is not None and SCAN_MIN <= v <= MAX_CD_READ_MS:
                        snapshot[addr] = v
                    elif v is not None:
                        del snapshot[addr]
            continue

        # --- Phase 3: confirm by watching values tick DOWN ---
        still_confirming: dict[int, list[tuple[float, float]]] = {}
        for addr, readings in confirming.items():
            val = read_f64(mem, addr)
            if val is None:
                continue
            readings.append((val, now))

            # check last CONFIRM_POLLS readings are strictly decreasing
            vals = [r[0] for r in readings[-CONFIRM_POLLS:]]
            if len(vals) >= CONFIRM_POLLS and all(
                vals[i] > vals[i + 1] for i in range(len(vals) - 1)
            ):
                # confirmed cooldown!
                peak = jumped[addr]
                print(f"\nFound cooldown address: {addr:#x}")
                print(f"  Peak: {fmt(peak)}  Current: {fmt(val)}")
                print(f"\nTo set instant reuse:")
                print(f"  python cooldown.py --address {addr:#x} --zero")
                print(f"To hold a specific cooldown:")
                print(f"  python cooldown.py --address {addr:#x} --ms 500")
                return  # exit after first confirmed find

            if len(readings) < 20:  # give up after 20 polls (~10 s)
                still_confirming[addr] = readings

        confirming = still_confirming
        if not confirming and jumped:
            print("  Could not confirm any candidate — false jump, resetting.")
            jumped.clear()
            # refresh snapshot
            snapshot = scan_heap(mem)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--find", action="store_true",
                    help="auto-find cooldown address")
    ap.add_argument("--skill",
                    help="skill name to search in memory (use with --find)")
    ap.add_argument("--cooldown", type=float, metavar="SECONDS",
                    help="expected cooldown in seconds to narrow results (use with --skill)")
    ap.add_argument("--address",
                    help="f64 skill cooldown address in hex (e.g. 0x1A2B3C4D)")
    ap.add_argument("--ms", type=float, help=f"{MIN_CD_MS} to {MAX_CD_WRITE_MS} ms (write cap)")
    ap.add_argument("--seconds", type=float, help="same as --ms but in seconds")
    ap.add_argument("--zero", action="store_true", help="set cooldown to 0.0 ms")
    ap.add_argument("--reset", action="store_true", help="restore saved value")
    ap.add_argument("--process", default="SkyClient.exe")
    args = ap.parse_args()

    if sys.platform != "win32":
        raise probe.ProbeError("Run this on the Windows PC where the game is running.")

    mem = probe.open_windows(args.process)

    if args.find and args.skill:
        find_by_name(mem, args.skill, args.cooldown)
        return

    if args.find:
        do_find(mem)
        return

    if not args.address:
        ap.error("Provide --address or use --find to auto-detect.")

    try:
        addr = int(args.address, 0)
    except ValueError:
        ap.error(f"--address must be a hex integer, got: {args.address!r}")

    target_ms: float | None = None
    if args.zero:
        target_ms = 0.0
    if args.seconds is not None:
        target_ms = args.seconds * 1000.0
    if args.ms is not None:
        target_ms = args.ms

    if target_ms is not None and not (MIN_CD_MS <= target_ms <= MAX_CD_WRITE_MS):
        ap.error(f"cooldown must be {MIN_CD_MS} – {MAX_CD_WRITE_MS} ms (write cap)")

    current = read_cd(mem, addr)
    if current is None:
        raise probe.ProbeError(
            f"Address {addr:#x} does not look like a skill cooldown field "
            f"(value out of [{MIN_CD_MS}, {MAX_CD_READ_MS}] ms or unreadable)."
        )
    print(f"Address {addr:#x}  current cooldown {fmt(current)}")

    if args.reset:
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
