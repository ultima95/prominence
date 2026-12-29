"""Runs the finder against a fake game. The real client still needs a live check."""
import math
import pathlib
import struct
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import find_game_main as fgm  # noqa: E402
import zoom  # noqa: E402

BASE, HEAP = 0x7FF600000000, 0x20000000
CAM, MAIN, SHIP = 0x100, 0x800, 0x1000
SLOT = 0x5200


class FakeMem:
    def __init__(self, camera_gap=240):
        img, self.heap = bytearray(0x8000), bytearray(0x4000)
        for i, (cls, obj) in enumerate((("CCamera", CAM), ("CINFGameMain", MAIN), ("CShuttleChild", SHIP))):
            td, col, vt = 0x1000 + i * 0x100, 0x2000 + i * 0x100, 0x3000 + i * 0x100
            name = b".?AV" + cls.encode() + b"@@\0"
            img[td + 16:td + 16 + len(name)] = name
            struct.pack_into("<6I", img, col, 1, 0, 0, td, 0, col)
            struct.pack_into("<Q", img, vt, BASE + col)
            struct.pack_into("<Q", self.heap, obj, BASE + vt + 8)
        fov, aspect, far = math.radians(72), 16 / 9, 100000.0
        x, y = zoom.scales(fov, aspect)
        d = far / (far - 1)
        struct.pack_into("<20f", self.heap, CAM + 208, fov, aspect, 1, far,
                         x, 0, 0, 0, 0, y, 0, 0, 0, 0, d, 1, 0, 0, -d, 0)
        for slot, obj in ((SLOT, MAIN), (SLOT - camera_gap, CAM), (SLOT - 16, SHIP), (0x6000, CAM)):
            struct.pack_into("<Q", img, slot, HEAP + obj)
        self.img = bytes(img)

    def module(self):
        return BASE, len(self.img)

    def heap_regions(self):
        yield HEAP, len(self.heap)

    def read(self, addr, size):
        for start, blob in ((BASE, self.img), (HEAP, self.heap)):
            if start <= addr < start + len(blob):
                return bytes(blob[addr - start:addr - start + size]).ljust(size, b"\0")
        return bytes(size)


class FinderTest(unittest.TestCase):
    def run_report(self, mem):
        lines = []
        return fgm.report(mem, lines.append), "\n".join(lines)

    def test_confirms_the_slot_with_both_ends(self):
        found, text = self.run_report(FakeMem())
        self.assertEqual(found, [BASE + SLOT])
        self.assertIn("-16  0x%X  CShuttleChild" % (BASE + SLOT - 16), text)

    def test_different_gap_is_not_confirmed_but_shows_real_one(self):
        found, text = self.run_report(FakeMem(camera_gap=232))
        self.assertEqual(found, [])
        self.assertIn("NO CERTAIN RESULT", text)
        self.assertIn("-232  0x%X  CCamera" % (BASE + SLOT - 232), text)

    def test_works_without_a_usable_camera(self):
        mem = FakeMem()
        struct.pack_into("<f", mem.heap, CAM + 208, 99.0)
        found, text = self.run_report(mem)
        self.assertEqual(found, [])
        self.assertIn("points to CINFGameMain: yes", text)


if __name__ == "__main__":
    unittest.main()
