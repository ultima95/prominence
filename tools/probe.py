"""THROWAWAY SPIKE: can we read player and monster state from SkyClient without a GamePack?

Read-only. Opens the game with read/query rights only, never writes to it, and
stops if a known anti-cheat service is running or if Windows denies access.

    python probe.py --name YourCharacter            one report
    python probe.py --name YourCharacter --watch    live view, Ctrl+C to stop

How it works: the 64-bit client carries MSVC class names (RTTI). Class name ->
type descriptor -> object locator -> vtable -> every live object of that class.
Field positions are then measured on the live objects, because the ao-4.6 source
is an older 32-bit build whose object offsets do not carry over.
"""
import argparse
import json
import math
import struct
import subprocess
import sys
import time
from collections import Counter

CLASSES = ("CShuttleChild", "CMonsterData", "CEnemyData", "CItemData")
AC_SERVICES = ("EasyAntiCheat", "EasyAntiCheat_EOS", "BEService", "xhunter1", "vgc")
OBJECT_BYTES = 0x6000
CHUNK = 4 << 20

# Offsets relative to CharacterName inside struct CHARACTER (ao-4.6 AtumParam.h).
# That struct holds no pointers, so its layout is the same in 32 and 64 bit.
CHARACTER = {
    "gear_kind": (30, "H"), "level": (96, "B"), "exp": (100, "d"),
    "hp_max": (144, "h"), "hp": (148, "f"), "shield_max": (152, "h"), "shield": (156, "f"),
    "sp_max": (160, "h"), "sp": (162, "h"), "fuel_max": (164, "h"), "fuel": (168, "f"),
    "map_id": (228, "H"), "channel": (230, "H"),
}
# MSG_FC_CHARACTER_GET_MONSTER_INFO_OK: (hp, unit_kind, max_hp) offsets from its start,
# for each combination of AVECTOR3 size and struct packing.
MONSTER_LAYOUTS = {
    "short vec, aligned": (4, 8, 40), "float vec, aligned": (4, 8, 48),
    "short vec, packed": (2, 6, 32), "float vec, packed": (2, 6, 44),
}


class ProbeError(Exception):
    pass


def u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def find_all(blob, pattern, align=1):
    at = blob.find(pattern)
    while at >= 0:
        if at % align == 0:
            yield at
        at = blob.find(pattern, at + 1)


def find_vtables(image, base, class_name):
    """Primary vtable addresses of class_name in a mapped x64 image."""
    out = []
    for s in find_all(image, b".?AV" + class_name.encode() + b"@@\0"):
        descriptor_rva = s - 16
        for hit in find_all(image, struct.pack("<I", descriptor_rva), 4):
            col = hit - 12
            if col < 0 or col + 24 > len(image):
                continue
            # signature 1 = x64, offset 0 = primary base, last field = own RVA
            if u32(image, col) != 1 or u32(image, col + 4) != 0 or u32(image, col + 20) != col:
                continue
            out += [base + p + 8 for p in find_all(image, struct.pack("<Q", base + col), 8)]
    return out


def find_objects(mem, vtables):
    """{class: [address]} for {class: [vtable]}."""
    found = {name: [] for name in vtables}
    patterns = [(n, struct.pack("<Q", v)) for n, vs in vtables.items() for v in vs]
    for start, size in mem.heap_regions():
        for off in range(0, size, CHUNK):
            blob = mem.read(start + off, min(CHUNK, size - off))
            for name, pattern in patterns:
                found[name] += [start + off + a for a in find_all(blob, pattern, 8)]
    return found


def vec3(blob, off):
    if off < 0 or off + 12 > len(blob):
        return None
    v = struct.unpack_from("<3f", blob, off)
    return v if all(math.isfinite(c) for c in v) else None


def is_unit(v):
    return v is not None and abs(math.sqrt(sum(c * c for c in v)) - 1) < 0.02


def pose_offsets(blob, limit=0x200):
    """Offsets where position, next position, up, velocity direction sit in a row."""
    out = []
    for off in range(8, limit, 4):
        pos, nxt, up, vel = (vec3(blob, off + d) for d in (0, 12, 24, 36))
        if pos is None or nxt is None or not (is_unit(up) and is_unit(vel)):
            continue
        if abs(sum(a * b for a, b in zip(up, vel))) > 0.1:
            continue
        if max(map(abs, pos)) > 1e5 or max(map(abs, pos)) < 1 or math.dist(pos, nxt) > 1000:
            continue
        out.append(off)
    return out


def vote(blobs, candidates_of, minimum=0.6):
    """The candidate most objects agree on, or None."""
    votes = Counter(c for b in blobs for c in set(candidates_of(b)))
    if not votes:
        return None
    best, n = votes.most_common(1)[0]
    return best if n >= max(1, minimum * len(blobs)) else None


def monster_hp_candidates(blob):
    for label, (hp_at, kind_at, max_at) in MONSTER_LAYOUTS.items():
        for off in range(0x40, len(blob) - max_at - 4, 2):
            hp, kind = struct.unpack_from("<ii", blob, off + hp_at)
            if not (0 < hp < 50_000_000 and 1_000_000 <= kind < 100_000_000):
                continue
            if hp <= struct.unpack_from("<i", blob, off + max_at)[0] < 50_000_000:
                yield (label, off)


def read_character(blob, name):
    """(name offset, fields) of a plausible CHARACTER in blob, or (None, None)."""
    for at in find_all(blob, name.encode("utf-8") + b"\0"):
        if at + 244 > len(blob):
            continue
        f = {k: struct.unpack_from("<" + t, blob, at + o)[0] for k, (o, t) in CHARACTER.items()}
        if not (1 <= f["level"] <= 200 and f["hp_max"] > 0 and f["fuel_max"] > 0):
            continue
        if 0 <= f["hp"] <= f["hp_max"] * 3 and 0 <= f["fuel"] <= f["fuel_max"] * 3:
            return at, f
    return None, None


class Probe:
    def __init__(self, mem, name):
        self.mem, self.name = mem, name
        base, size = mem.module()
        image = b"".join(mem.read(base + o, min(CHUNK, size - o)) for o in range(0, size, CHUNK))
        self.vtables = {c: find_vtables(image, base, c) for c in CLASSES}
        if not self.vtables["CShuttleChild"]:
            raise ProbeError("Class names not found in the client. It may be packed; this approach will not work.")
        self.pose = self.monster_hp = None
        self.scan()

    def scan(self):
        self.objects = find_objects(self.mem, self.vtables)

    def blobs(self, cls):
        vts = {struct.pack("<Q", v) for v in self.vtables[cls]}
        for a in self.objects[cls]:
            b = self.mem.read(a, OBJECT_BYTES)
            if b[:8] in vts:            # still alive, not freed since the scan
                yield a, b

    def snapshot(self):
        ships, monsters = list(self.blobs("CShuttleChild")), list(self.blobs("CMonsterData"))
        if self.pose is None:
            self.pose = vote([b for _, b in ships + monsters], pose_offsets)
        if self.monster_hp is None and monsters:
            self.monster_hp = vote([b for _, b in monsters], monster_hp_candidates)

        me = {"position": None, "name_offset": None, "stats": None}
        for _, b in ships:
            at, stats = read_character(b, self.name)
            if stats or len(ships) == 1:
                me = {"position": vec3(b, self.pose) if self.pose else None,
                      "name_offset": at, "stats": stats}
                break

        out = []
        for _, b in monsters:
            m = {"position": vec3(b, self.pose) if self.pose else None}
            if self.monster_hp:
                label, off = self.monster_hp
                hp_at, kind_at, max_at = MONSTER_LAYOUTS[label]
                m.update((k, struct.unpack_from("<i", b, off + o)[0])
                         for k, o in (("hp", hp_at), ("kind", kind_at), ("hp_max", max_at)))
            if m["position"] and me["position"]:
                m["distance"] = round(math.dist(m["position"], me["position"]), 1)
            out.append(m)
        out.sort(key=lambda m: m.get("distance", 1e9))
        return {
            "classes_found": {c: len(v) for c, v in self.vtables.items()},
            "objects_found": {c: len(v) for c, v in self.objects.items()},
            "pose_offset": self.pose, "monster_hp_layout": self.monster_hp,
            "player": me, "monsters": out,
        }


def open_windows(process_name):
    import ctypes
    from ctypes import wintypes as w

    for svc in AC_SERVICES:
        q = subprocess.run(["sc", "query", svc], capture_output=True, text=True, errors="replace")
        if "RUNNING" in q.stdout:
            raise ProbeError(f"Anti-cheat service {svc} is running. Stopping; this tool does not work around it.")

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    ps = ctypes.WinDLL("psapi", use_last_error=True)

    class MBI(ctypes.Structure):
        _fields_ = [("base", ctypes.c_uint64), ("alloc", ctypes.c_uint64), ("alloc_protect", w.DWORD),
                    ("pad1", w.DWORD), ("size", ctypes.c_uint64), ("state", w.DWORD),
                    ("protect", w.DWORD), ("type", w.DWORD), ("pad2", w.DWORD)]

    k.OpenProcess.restype = w.HANDLE
    k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    k.ReadProcessMemory.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                    ctypes.POINTER(ctypes.c_size_t)]
    k.VirtualQueryEx.restype = ctypes.c_size_t
    k.VirtualQueryEx.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
    ps.EnumProcessModulesEx.argtypes = [w.HANDLE, ctypes.POINTER(ctypes.c_void_p), w.DWORD,
                                        ctypes.POINTER(w.DWORD), w.DWORD]

    listing = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {process_name}", "/FO", "CSV", "/NH"],
                             capture_output=True, text=True, errors="replace").stdout
    pids = [int(line.split('","')[1]) for line in listing.splitlines() if line.startswith('"')]
    if len(pids) != 1:
        raise ProbeError(f"Expected one running {process_name}, found {len(pids)}.")
    handle = k.OpenProcess(0x0010 | 0x0400, False, pids[0])   # VM_READ | QUERY_INFORMATION
    if not handle:
        raise ProbeError(f"Windows denied read access (error {ctypes.get_last_error()}). "
                         "If the game runs as administrator, run this as administrator too.")

    class Mem:
        pid = pids[0]

        def _raw(self, addr, size):
            buf, got = ctypes.create_string_buffer(size), ctypes.c_size_t(0)
            k.ReadProcessMemory(handle, addr, buf, size, ctypes.byref(got))
            return buf.raw if got.value == size else None

        def read(self, addr, size):
            whole = self._raw(addr, size)
            if whole is not None:
                return whole
            out, end = [], addr + size          # unreadable pages come back as zeros
            while addr < end:
                n = min(0x1000 - addr % 0x1000, end - addr)
                out.append(self._raw(addr, n) or bytes(n))
                addr += n
            return b"".join(out)

        def module(self):
            mod, need = ctypes.c_void_p(), w.DWORD()
            if not ps.EnumProcessModulesEx(handle, ctypes.byref(mod), ctypes.sizeof(mod), ctypes.byref(need), 3):
                raise ProbeError(f"Cannot list game modules (error {ctypes.get_last_error()}).")
            head = self.read(mod.value, 0x1000)
            pe = u32(head, 0x3C)
            if struct.unpack_from("<H", head, pe + 24)[0] != 0x20B:
                raise ProbeError("This client is 32-bit; the probe only supports the 64-bit client.")
            return mod.value, u32(head, pe + 24 + 56)

        def heap_regions(self):
            addr, m = 0x10000, MBI()
            while addr < 0x7FFFFFFF0000 and k.VirtualQueryEx(handle, addr, ctypes.byref(m), ctypes.sizeof(m)):
                # committed, private, plain read/write
                if m.state == 0x1000 and m.type == 0x20000 and m.protect == 0x04:
                    yield m.base, m.size
                addr = m.base + m.size

    return Mem()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True, help="character name, exactly as shown in game")
    ap.add_argument("--process", default="SkyClient.exe")
    ap.add_argument("--watch", action="store_true")
    args = ap.parse_args()
    if sys.platform != "win32":
        raise ProbeError("Run this on the Windows PC where the game is running.")

    probe = Probe(open_windows(args.process), args.name)
    snap = probe.snapshot()
    with open("probe_report.json", "w") as f:
        json.dump(snap, f, indent=2)
    print(json.dumps({**snap, "monsters": snap["monsters"][:10]}, indent=2))
    print("Full report: probe_report.json")
    last_scan = time.monotonic()
    while args.watch:
        if time.monotonic() - last_scan > 5:    # pick up newly spawned monsters
            probe.scan()
            last_scan = time.monotonic()
        snap = probe.snapshot()
        print(time.strftime("%H:%M:%S"), "me", snap["player"]["position"], snap["player"]["stats"],
              "| nearest", snap["monsters"][:3])
        time.sleep(0.5)


if __name__ == "__main__":
    try:
        main()
    except ProbeError as e:
        sys.exit(f"STOPPED: {e}")
    except KeyboardInterrupt:
        pass
