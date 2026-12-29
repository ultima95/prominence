"""Camera math unit tests. Run on macOS or Windows — no game process needed."""
import math
import struct
import unittest

from prominence.core.memory import camera_math

ASPECT_16_9 = 16 / 9


class FakeReader:
    """Minimal reader over a bytearray, matches the read_bytes API expected by camera_math."""

    def __init__(self, fov_rad=math.radians(72), aspect=ASPECT_16_9, near=1.0, far=100000.0):
        self._buf = bytearray(512)
        x, y = camera_math.scales(fov_rad, aspect)
        d = far / (far - near)
        # FOV block at +208
        struct.pack_into('<4f', self._buf, camera_math.FOV_RAD, fov_rad, aspect, near, far)
        # Projection matrix at +224 (column-major 4x4; only non-zero diag elements)
        proj = [x, 0, 0, 0,  0, y, 0, 0,  0, 0, d, 1,  0, 0, -near * d, 0]
        struct.pack_into('<16f', self._buf, camera_math.PROJ_X, *proj)

    def read_bytes(self, addr: int, size: int) -> bytes:
        return bytes(self._buf[addr:addr + size])


class TestScalesReferenceValues(unittest.TestCase):

    def test_72_deg_16x9(self):
        """Check: 72° vertical, 16:9 → x≈0.7742, y≈1.3764"""
        x, y = camera_math.scales(math.radians(72), ASPECT_16_9)
        self.assertAlmostEqual(y, 1.3764, places=3)
        self.assertAlmostEqual(x, 0.7742, places=3)

    def test_100_deg_16x9(self):
        """Check: 100° vertical, 16:9 → x≈0.4720, y≈0.8391"""
        x, y = camera_math.scales(math.radians(100), ASPECT_16_9)
        self.assertAlmostEqual(y, 0.8391, places=3)
        self.assertAlmostEqual(x, 0.4720, places=3)

    def test_x_y_ratio_equals_aspect(self):
        """proj_y / proj_x must equal aspect for picture not to stretch."""
        x, y = camera_math.scales(math.radians(80), ASPECT_16_9)
        self.assertAlmostEqual(y / x, ASPECT_16_9, places=5)


class TestReadLens(unittest.TestCase):

    def test_valid_camera_returns_lens(self):
        reader = FakeReader()
        lens = camera_math.read_lens(reader, 0)
        self.assertIsNotNone(lens)
        fov_r, aspect = lens
        self.assertAlmostEqual(math.degrees(fov_r), 72, places=3)
        self.assertAlmostEqual(aspect, ASPECT_16_9, places=5)

    def test_invalid_proj34_returns_none(self):
        reader = FakeReader()
        # Corrupt _34 (m[11] at PROJ_X + 11*4 = 224 + 44 = 268)
        struct.pack_into('<f', reader._buf, camera_math.PROJ_X + 44, 0.5)
        self.assertIsNone(camera_math.read_lens(reader, 0))

    def test_fov_out_of_range_returns_none(self):
        reader = FakeReader(fov_rad=0.1)   # < 0.2 → invalid
        self.assertIsNone(camera_math.read_lens(reader, 0))

    def test_nonzero_off_diagonal_returns_none(self):
        reader = FakeReader()
        # Set m[1] (off-diagonal) to non-zero
        struct.pack_into('<f', reader._buf, camera_math.PROJ_X + 4, 0.1)
        self.assertIsNone(camera_math.read_lens(reader, 0))


class TestApplyAndRestore(unittest.TestCase):

    def test_apply_then_restore_matches_original(self):
        reader = FakeReader(fov_rad=math.radians(72))
        orig_x = struct.unpack_from('<f', reader._buf, camera_math.PROJ_X)[0]
        orig_y = struct.unpack_from('<f', reader._buf, camera_math.PROJ_Y)[0]

        # Apply 100° — game's +208 stays at 72°
        lens = camera_math.read_lens(reader, 0)
        self.assertIsNotNone(lens)
        _, aspect = lens
        x100, y100 = camera_math.scales(math.radians(100), aspect)
        struct.pack_into('<f', reader._buf, camera_math.PROJ_X, x100)
        struct.pack_into('<f', reader._buf, camera_math.PROJ_Y, y100)

        # Restore by re-reading +208 (unchanged)
        lens2 = camera_math.read_lens(reader, 0)
        self.assertIsNotNone(lens2)
        fov2, asp2 = lens2
        x_r, y_r = camera_math.scales(fov2, asp2)
        self.assertAlmostEqual(x_r, orig_x, places=4)
        self.assertAlmostEqual(y_r, orig_y, places=4)

    def test_apply_changes_only_proj_x_and_proj_y(self):
        reader = FakeReader(fov_rad=math.radians(72))
        before = bytes(reader._buf)
        lens = camera_math.read_lens(reader, 0)
        _, aspect = lens
        x, y = camera_math.scales(math.radians(100), aspect)
        struct.pack_into('<f', reader._buf, camera_math.PROJ_X, x)
        struct.pack_into('<f', reader._buf, camera_math.PROJ_Y, y)
        after = bytes(reader._buf)

        changed_offsets = {i // 4 * 4 for i in range(len(before)) if before[i] != after[i]}
        self.assertEqual(changed_offsets, {camera_math.PROJ_X, camera_math.PROJ_Y})


class TestNoWriteToInvalidCamera(unittest.TestCase):

    def test_read_lens_returns_none_for_invalid(self):
        """Calling code must check read_lens result before writing."""
        reader = FakeReader()
        struct.pack_into('<f', reader._buf, camera_math.PROJ_X + 44, 0.5)  # corrupt _34
        lens = camera_math.read_lens(reader, 0)
        self.assertIsNone(lens)
        # No write should have happened — the check is on the caller (this is the contract)


if __name__ == '__main__':
    unittest.main()
