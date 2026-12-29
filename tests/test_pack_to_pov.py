"""Attach -> find the camera -> POV write, with a fake game. Runs on macOS or Windows."""
import json
import logging
import math
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from prominence.core.features.auto_farm.pov_feature import PovFeature
from prominence.core.memory import camera_finder, camera_math
from prominence.core.process.session_manager import SessionManager
from prominence.game_pack_local import load_game_pack

sys.path.insert(0, str(Path(__file__).parents[1] / 'tools'))
import zoom  # noqa: E402

GAME_MAIN, CAM = 0x1410269F8, 0x70B7D0A0
BASE, HEAP = 0x140000000, 0x70B7D000
VTABLE = BASE + 0x3008
PROFILE = SimpleNamespace(key='skyclient_dx11', process_name='SkyClient.exe')


class FakeGame:
    """Reader and write service over one camera, reached through game_main - 240."""

    def __init__(self):
        self.cam = bytearray(512)
        x, y = camera_math.scales(math.radians(72), 1.4)
        d = 100000 / 99999
        struct.pack_into('<Q', self.cam, 0, VTABLE)
        struct.pack_into('<4f', self.cam, 208, math.radians(72), 1.4, 1, 100000)
        struct.pack_into('<16f', self.cam, 224, x, 0, 0, 0, 0, y, 0, 0, 0, 0, d, 1, 0, 0, -d, 0)

        self.image = bytearray(0x4000)      # class name -> locator -> vtable, as MSVC lays it out
        self.image[0x1010:0x1010 + 13] = b'.?AVCCamera@@'
        struct.pack_into('<6I', self.image, 0x2000, 1, 0, 0, 0x1000, 0, 0x2000)
        struct.pack_into('<Q', self.image, 0x3000, BASE + 0x2000)
        struct.pack_into('<Q', self.image, 0x3F00, CAM)      # global pointer to the camera
        self.extra = b''                    # more heap after the camera
        self.heap_searches = 0

    def read_ptr64(self, addr):
        if addr == GAME_MAIN - 240:
            return CAM
        return struct.unpack('<Q', self.read_bytes(addr, 8))[0]

    def read_f32(self, addr):
        return struct.unpack('<f', self.read_bytes(addr, 4))[0]

    def read_bytes(self, addr, size):
        return bytes(self.cam[addr - CAM:addr - CAM + size])

    def module(self):
        return BASE, len(self.image)

    def heap_regions(self):
        self.heap_searches += 1
        yield HEAP, 0x1000

    def global_regions(self, base, size):
        yield BASE + 0x3800, 0x800

    def read(self, addr, size):
        if addr >= BASE:
            return bytes(self.image[addr - BASE:addr - BASE + size])
        heap = (bytes(CAM - HEAP) + bytes(self.cam) + self.extra).ljust(0x2000, b'\0')
        return heap[addr - HEAP:addr - HEAP + size].ljust(size, b'\0') if HEAP <= addr < HEAP + 0x2000 else bytes(size)

    def write_f32(self, addr, value):
        struct.pack_into('<f', self.cam, addr - CAM, value)

    def fov(self):
        return math.degrees(2 * math.atan(1 / struct.unpack_from('<f', self.cam, 244)[0]))


def attach(pack_text):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / 'pack.json'
        path.write_text(pack_text, encoding='utf-8')
        pack = load_game_pack(path)
    sm = SessionManager()
    with mock.patch.object(sm, 'find_pid', return_value=1), \
            mock.patch('prominence.core.process.session_manager.sys.platform', 'darwin'):
        return sm.attach(PROFILE, pack)


def no_search(message='nothing there', kind=camera_finder.CameraNotFound):
    def find(pid, stopped, thorough):
        raise kind(message)
    return find


class PackToPovTest(unittest.TestCase):

    def start(self, pack='{}', find=None):
        """(session, game, feature); the feature has finished its first search."""
        session = attach(pack)
        game = session._reader = FakeGame()
        self.searches = []

        def search(pid, stopped, thorough):
            self.searches.append(pid)
            return camera_finder.search(game, stopped, thorough)
        pov = PovFeature(find or search)
        pov.set_fov(session, game, 72)
        self.settle(pov)
        return session, game, pov

    def settle(self, pov):
        search = pov._search        # None once a camera is in use
        if search is not None:
            search.thread.join()

    def test_works_without_game_main(self):
        session, game, pov = self.start()
        self.assertTrue(pov.set_fov(session, game, 120))
        self.assertAlmostEqual(game.fov(), 120, places=3)
        self.assertEqual((pov.status, self.searches), ('', [1]))
        self.assertTrue(pov.disable(session, game))
        self.assertAlmostEqual(game.fov(), 72, places=3)

    def test_wrong_game_main_does_not_matter(self):
        session, game, pov = self.start('{"bases": {"game_main": 4096}}')
        self.assertTrue(pov.set_fov(session, game, 120))

    def test_game_main_is_the_backup(self):
        for text in (str(GAME_MAIN), hex(GAME_MAIN), json.dumps(hex(GAME_MAIN))):
            with self.subTest(game_main=text):
                session, game, pov = self.start('{"bases": {"game_main": %s, "shuttle": 0}}' % text, no_search())
                self.assertTrue(pov.set_fov(session, game, 120))
                self.assertAlmostEqual(game.fov(), 120, places=3)
                self.assertEqual(pov.status, '')

    def test_failure_is_explained_and_retried_later(self):
        session, game, pov = self.start(find=no_search('be in game'))
        self.assertFalse(pov.set_fov(session, game, 120))
        self.assertEqual(pov.status, 'be in game')
        first = pov._search
        pov.set_fov(session, game, 120)
        self.assertIs(pov._search, first)           # no new search on every tick
        first.finished_at -= 10
        pov.set_fov(session, game, 120)
        self.assertIsNot(pov._search, first)

    def test_anticheat_stops_everything_including_the_backup(self):
        find = no_search('anti-cheat', camera_finder.AntiCheatActive)
        session, game, pov = self.start('{"bases": {"game_main": %d}}' % GAME_MAIN, find)
        before = bytes(game.cam)
        self.assertFalse(pov.set_fov(session, game, 120))
        self.assertFalse(pov.set_distance(session, game, 500))
        self.assertEqual((pov.status, bytes(game.cam)), ('anti-cheat', before))

    def test_destroyed_camera_is_not_written_and_is_searched_again(self):
        session, game, pov = self.start()
        self.assertTrue(pov.set_fov(session, game, 120))
        struct.pack_into('<Q', game.cam, 0, 0)      # freed, the rest of the bytes still look fine
        before = bytes(game.cam)
        self.assertFalse(pov.set_fov(session, game, 90))
        self.assertFalse(pov.set_distance(session, game, 500))
        self.assertEqual(before, bytes(game.cam))
        self.settle(pov)
        struct.pack_into('<Q', game.cam, 0, VTABLE)
        pov._search.finished_at -= 10
        pov.set_fov(session, game, 90)
        self.settle(pov)
        self.assertTrue(pov.set_fov(session, game, 90))
        self.assertEqual(len(self.searches), 3)

    def test_global_pointer_avoids_the_full_search(self):
        game = FakeGame()
        game.extra = bytes(game.cam)                    # a second, unused camera does not confuse it
        found = camera_finder.search(game)
        self.assertEqual((found.address, found.how, game.heap_searches), (CAM, 'pointer in the exe', 0))

    def test_full_search_when_no_global_pointer(self):
        game = FakeGame()
        struct.pack_into('<Q', game.image, 0x3F00, CAM + 8)      # points at something else
        with self.assertRaisesRegex(camera_finder.CameraNotFound, 'No camera yet'):
            camera_finder.search(game, thorough=False)
        self.assertEqual(game.heap_searches, 0)
        found = camera_finder.search(game)
        self.assertEqual((found.address, found.how, game.heap_searches), (CAM, 'full memory search', 1))

    def test_two_cameras_are_refused(self):
        game = FakeGame()
        struct.pack_into('<Q', game.image, 0x3F00, 0)
        game.extra = bytes(game.cam)
        with self.assertRaisesRegex(camera_finder.CameraNotFound, 'Found 2'):
            camera_finder.search(game)

    def test_ticking_a_box_upgrades_a_quick_look_at_once(self):
        session = attach('{}')
        game = session._reader = FakeGame()
        struct.pack_into('<Q', game.image, 0x3F00, 0)
        pov = PovFeature(lambda pid, stopped, thorough: camera_finder.search(game, stopped, thorough))
        pov.look(session, thorough=False)
        self.settle(pov)
        self.assertIsNone(pov.look(session, thorough=False))
        self.assertEqual(game.heap_searches, 0)
        pov.set_fov(session, game, 100)
        self.settle(pov)
        self.assertTrue(pov.set_fov(session, game, 100))
        self.assertEqual(game.heap_searches, 1)

    def test_refused_write_is_reported(self):
        session, game, pov = self.start()
        deaf = SimpleNamespace(write_f32=lambda *a: None)
        self.assertFalse(pov.set_fov(session, deaf, 120))
        self.assertIn('administrator', pov.status)
        self.assertTrue(pov.set_fov(session, game, 120))
        self.assertEqual(pov.status, '')

    def test_camera_info(self):
        session, game, pov = self.start()
        pov.set_fov(session, game, 120)
        pov.set_distance(session, game, 5000)
        info = pov.camera(session)
        self.assertEqual((info['address'], round(info['fov']), round(info['game_fov']), round(info['distance'])),
                         (CAM, 120, 72, 5000))

    def test_untick_never_starts_a_search(self):
        session = attach('{}')
        game = session._reader = FakeGame()
        pov = PovFeature(lambda *a: self.fail('searched'))
        self.assertFalse(pov.disable(session, game))
        self.assertFalse(pov.set_distance(session, game))
        self.assertIsNone(pov._search)

    def test_distance_matches_zoom_tool_and_restores(self):
        session, game, pov = self.start()
        pov.set_fov(session, game, 72)
        pov.disable(session, game)
        before = bytes(game.cam)
        for distance in (60, 300, 1000, 5000, 1_000_000):
            self.assertTrue(pov.set_distance(session, game, distance))
            got = [struct.unpack_from('<f', game.cam, o)[0] for o in (264, 280, 284)]
            for a, b in zip(got, zoom.slide(1, 100000, distance - 60)):
                self.assertAlmostEqual(a, b, delta=1e-6 * max(1, abs(b)))
            self.assertIsNotNone(zoom.read_lens(bytes(game.cam)))
        self.assertTrue(pov.set_fov(session, game, 100))        # FOV still works while pulled back
        self.assertTrue(pov.disable(session, game))
        self.assertTrue(pov.set_distance(session, game))
        self.assertEqual(before, bytes(game.cam))
        self.assertEqual(self.searches, [1])                    # one search for all of this

    def test_same_vtables_as_the_zoom_tool(self):
        image = bytes(FakeGame().image)
        self.assertEqual(sorted(camera_finder.find_vtables(image, BASE)),
                         zoom.probe.find_vtables(image, BASE, 'CCamera'))

    def test_unset_bases_stay_unset(self):
        self.assertEqual(attach('{"bases": {"game_main": 0, "shuttle": 0}}')._bases, {})
        self.assertEqual(attach('{}')._bases, {})

    def test_shipped_pack_is_valid(self):
        for path in (Path(__file__).parents[1] / 'data' / 'game_packs').glob('*.json'):
            json.loads(path.read_text(encoding='utf-8'))


def setUpModule():
    logging.disable(logging.WARNING)      # failed searches are expected here


def tearDownModule():
    logging.disable(logging.NOTSET)


if __name__ == '__main__':
    unittest.main()
