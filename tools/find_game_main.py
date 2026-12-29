"""Find game_main by C++ class name. Read-only. Needs probe.py and zoom.py beside it.

    python find_game_main.py

Does not need a GamePack or the original Prominence. Be logged in and in game.

game_main is the address of a global pointer inside the exe (g_pGameMain in the ao-4.6
source). It should point to a CINFGameMain object, and the pointer 240 bytes before it
should point to the camera. Both ends are checked, so a wrong match is easy to spot.
"""
import argparse
import struct
import sys

import probe
import zoom

CAM_SLOT_FROM_GM = -240         # skyclient_dx11
NEARBY = 0x200


class Finder:
    def __init__(self, mem):
        self.mem = mem
        self.base, self.size = mem.module()
        self.image = b"".join(mem.read(self.base + o, min(probe.CHUNK, self.size - o))
                              for o in range(0, self.size, probe.CHUNK))

    def pointer(self, slot):
        off = slot - self.base
        return struct.unpack_from("<Q", self.image, off)[0] if 0 <= off <= len(self.image) - 8 else 0

    def class_of(self, obj):
        """C++ class name of the object at obj, or None."""
        if not 0x10000 <= obj < 0x7FFFFFFF0000 or obj % 8:
            return None
        vtable = struct.unpack("<Q", self.mem.read(obj, 8))[0]
        locator = self.pointer(vtable - 8) - self.base
        if vtable % 8 or not 0 < locator <= len(self.image) - 24:
            return None
        if probe.u32(self.image, locator) != 1 or probe.u32(self.image, locator + 20) != locator:
            return None
        at = probe.u32(self.image, locator + 12) + 16
        name = self.image[at:at + 200].split(b"\0")[0]
        return name[4:-2].decode("ascii", "replace") if name.startswith(b".?AV") else None

    def slots_holding(self, objects):
        return sorted(self.base + o for a in objects
                      for o in probe.find_all(self.image, struct.pack("<Q", a), 8))

    def candidates(self, camera):
        """[(game_main, points at CINFGameMain, camera is 240 before it)], best first."""
        vtables = {"CINFGameMain": probe.find_vtables(self.image, self.base, "CINFGameMain")}
        mains = probe.find_objects(self.mem, vtables)["CINFGameMain"]
        slots = set(self.slots_holding(mains))
        if camera:
            slots |= {s - CAM_SLOT_FROM_GM for s in self.slots_holding([camera])}
        rows = [(s, self.pointer(s) in mains, bool(camera) and self.pointer(s + CAM_SLOT_FROM_GM) == camera)
                for s in slots]
        return sorted(rows, key=lambda r: (-(r[1] + r[2]), -r[1], r[0]))

    def neighbours(self, slot):
        """Named global pointers around slot, for working out a different layout."""
        for s in range(slot - NEARBY, slot + NEARBY + 8, 8):
            name = self.class_of(self.pointer(s))
            if name:
                yield s, name


def report(mem, out=print):
    f = Finder(mem)
    out(f"Exe base 0x{f.base:X}, size 0x{f.size:X}")
    try:
        camera = zoom.Camera(mem).addr
        out(f"Camera   0x{camera:X}")
    except probe.ProbeError as e:
        camera = None
        out(f"Camera   not found: {e}")
    rows = f.candidates(camera)
    for slot, is_main, has_camera in rows[:8]:
        verdict = "CONFIRMED" if is_main and has_camera else "unsure"
        out(f"  {verdict}: game_main = 0x{slot:X} (exe+0x{slot - f.base:X})  "
            f"points to CINFGameMain: {'yes' if is_main else 'no'}, camera at -240: {'yes' if has_camera else 'no'}")
    confirmed = [r[0] for r in rows if r[1] and r[2]]
    if len(confirmed) == 1:
        out(f'\nRESULT: game_main = 0x{confirmed[0]:X}\nGamePack: "bases": {{ "game_main": {confirmed[0]} }}')
    else:
        out(f"\nNO CERTAIN RESULT ({len(confirmed)} confirmed). Do not use the unsure ones for writes.")
    centre = confirmed[0] if confirmed else rows[0][0] if rows else None
    if centre:
        out("\nNamed global pointers nearby:")
        for s, name in f.neighbours(centre):
            out(f"  game_main{s - centre:+5d}  0x{s:X}  {name}")
    return confirmed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--process", default="SkyClient.exe")
    args = ap.parse_args()
    if sys.platform != "win32":
        raise probe.ProbeError("Run this on the Windows PC where the game is running.")
    report(probe.open_windows(args.process))


if __name__ == "__main__":
    try:
        main()
    except probe.ProbeError as e:
        sys.exit(f"STOPPED: {e}")
