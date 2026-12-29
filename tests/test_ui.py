"""The real windows against a fake game. Needs PySide6, no game; skipped without it."""
import ctypes
import logging
import os
import struct
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
if not hasattr(ctypes, 'WinDLL'):
    ctypes.WinDLL = lambda *a, **k: mock.MagicMock()    # q_a and q_m load kernel32 on import
try:
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication
except ImportError:
    raise unittest.SkipTest('PySide6 is not installed')

from prominence.core.memory import camera_finder, q_a
from prominence.ui import session_panel
from prominence.ui.main_window import MainWindow
from prominence.ui.widgets import Fold
from test_pack_to_pov import CAM, FakeGame

app = QApplication.instance() or QApplication([])


class UiTest(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.game, self.pids, self.stray = FakeGame(), [], []
        self.before = bytes(self.game.cam)

        def write(handle, addr, value):
            if CAM <= addr < CAM + 512:
                struct.pack_into('<f', self.game.cam, addr - CAM, value)
            else:
                self.stray.append(addr)
        for target, name, value in (
                (q_a, 'write_f32', write), (q_a, 'write_f64', write), (q_a, 'open_process_write', lambda *a: 1),
                (session_panel, 'find_game_packs_dir', lambda: self.dir)):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        patch = mock.patch('prominence.core.process.session_manager.find_pids', lambda name: list(self.pids))
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(logging.getLogger('prominence').handlers.clear)

    def window(self):
        w = MainWindow(QSettings(str(self.dir / 'settings.ini'), QSettings.Format.IniFormat))
        self.addCleanup(w.close)
        w._camera_panel.feature._find = lambda pid, stopped, thorough: camera_finder.search(self.game, stopped, thorough)
        attach = w._sm.attach

        def attach_fake(profile, pack):         # no Windows reader here, so the fake game stands in for it
            session = attach(profile, pack)
            session._reader = self.game
            return session
        w._sm.attach = attach_fake
        w.show()
        return w, w._session_panel, w._camera_panel

    def wait(self, until, seconds=3):
        end = time.monotonic() + seconds
        while not until():
            self.assertLess(time.monotonic(), end, 'timed out')
            app.processEvents()
            time.sleep(0.005)

    def test_connects_by_itself_without_any_pack(self):
        w, conn, cam = self.window()
        app.processEvents()
        self.assertEqual(conn.title.text(), 'Waiting for the game')
        self.assertFalse(conn.button.isVisible())
        self.pids = [7]
        conn.poll()
        self.wait(lambda: conn.detail.text() == 'Camera ready')
        self.assertEqual((conn.title.text(), conn.button.text()), ('Connected to SkyClient', 'Disconnect'))
        self.assertEqual(bytes(self.game.cam), self.before)      # connecting alone changes nothing

    def connected(self):
        self.pids = [7]
        w, conn, cam = self.window()
        conn.poll()
        self.wait(lambda: conn.detail.text() == 'Camera ready')
        return w, conn, cam

    def test_moving_a_slider_switches_it_on_and_normal_switches_off(self):
        w, conn, cam = self.connected()
        cam.fov.slider.setValue(100)
        self.assertTrue(cam.fov.is_on())
        self.assertAlmostEqual(self.game.fov(), 120, places=2)
        cam.distance.spin.setValue(1_000_000)
        self.assertEqual(cam.distance.slider.value(), cam.distance.slider.maximum())
        self.assertEqual(round(cam.feature.camera(w._sm.session)['distance']), 1_000_000)
        cam.normal_button.click()
        self.assertEqual(bytes(self.game.cam), self.before)
        self.assertFalse(cam.fov.is_on() or cam.distance.is_on() or cam.normal_button.isEnabled())

    def test_number_beyond_the_slider_is_kept(self):
        w, conn, cam = self.connected()
        cam.fov.spin.setValue(280)
        self.assertEqual(cam.fov.value(), 280)

    def test_disconnect_restores_and_stays_disconnected(self):
        w, conn, cam = self.connected()
        cam.fov.check.click()
        self.assertNotEqual(bytes(self.game.cam), self.before)
        conn.button.click()
        self.assertEqual(bytes(self.game.cam), self.before)
        conn.poll()
        self.assertFalse(w._sm.is_attached)
        conn.button.click()
        self.wait(lambda: round(self.game.fov()) == round(cam.fov.value()))      # the tick was kept

    def test_game_closing_and_coming_back(self):
        w, conn, cam = self.connected()
        cam.fov.check.click()
        self.pids = []
        conn.poll()
        self.assertEqual((w._sm.is_attached, conn.title.text()), (False, 'Waiting for the game'))
        self.game, self.pids = FakeGame(), [8]
        conn.poll()
        self.wait(lambda: round(self.game.fov()) == round(cam.fov.value()))

    def test_closing_the_app_restores_the_view(self):
        w, conn, cam = self.connected()
        cam.distance.check.click()
        w.close()
        self.assertEqual(bytes(self.game.cam), self.before)

    def test_broken_pack_is_explained_and_camera_still_works(self):
        (self.dir / 'bad.json').write_text('{"bases": {"game_main": 1')
        w, conn, cam = self.connected_with_note()
        self.assertIn('could not be read', conn.detail.text())
        cam.fov.check.click()
        self.assertEqual(round(self.game.fov()), round(cam.fov.value()))

    def connected_with_note(self):
        self.pids = [7]
        w, conn, cam = self.window()
        conn.poll()
        self.wait(lambda: conn.detail.text().startswith('Camera ready'))
        return w, conn, cam

    def test_failed_connection_is_shown_and_retried(self):
        self.pids = [7]
        w, conn, cam = self.window()
        real, w._sm.attach = w._sm.attach, mock.Mock(side_effect=session_panel.AttachError('no access'))
        conn.poll()
        self.assertEqual((conn.title.text(), conn.detail.text()), ('Could not connect', 'no access'))
        w._sm.attach = real
        conn.poll()
        self.assertTrue(w._sm.is_attached)

    def test_other_features_never_write_with_the_mock_pack(self):
        (self.dir / 'p.json').write_text(
            '{"profile": "skyclient_dx11", "bases": {"game_main": 5385644536}, "offsets": {"engine_speed": 0}}')
        w, conn, cam = self.connected()
        panel = w._features_panel
        self.assertFalse(panel._speed_check.isEnabled())
        panel._speed_check.setChecked(True)
        panel._turn_check.setChecked(True)
        self.assertEqual(self.stray, [])

    def test_values_are_remembered_but_not_switched_on(self):
        w, conn, cam = self.window()
        cam.fov.spin.setValue(110)
        w.close()
        w2, _, cam2 = self.window()
        self.assertEqual((cam2.fov.value(), cam2.fov.is_on()), (110, False))

    def test_pack_choice_and_profile(self):
        for name, profile in (('a', 'skyclient'), ('b', 'skyclient_dx11')):
            (self.dir / f'{name}.json').write_text('{"profile": "%s"}' % profile)
        w, conn, cam = self.window()
        self.assertEqual((conn.pack_name(), conn.profile().key), ('a', 'skyclient'))
        conn.choose_pack('b')
        self.assertEqual(conn.profile().key, 'skyclient_dx11')
        conn.choose_pack(session_panel.NO_PACK)
        self.assertEqual(conn.profile().key, 'skyclient_dx11')
        w._fill_pack_menu()
        self.assertEqual([a.text() for a in w._pack_menu.actions() if a.isChecked()], ['None (camera only)'])

    def test_diagnostics(self):
        w, conn, cam = self.connected()
        cam.fov.check.click()
        w._open_diagnostics()
        d = w._diagnostics
        d.refresh()
        self.assertEqual([row[0].text() for row in d._rows], ['✓', '✓', '✓'])
        self.assertIn('found by pointer in the exe', d._rows[2][2].text())
        logging.getLogger('prominence.x').info('look in %s', Path.home() / 'thing')
        text = d.report()
        self.assertIn('pid 7', text)
        self.assertIn('fov 100', text)
        self.assertNotIn(str(Path.home()), text)
        d._copy()
        self.assertEqual(QApplication.clipboard().text(), d.report())

    def test_reopened_log_is_not_doubled_and_threads_do_not_touch_widgets(self):
        w, conn, cam = self.window()
        for _ in range(3):
            w._open_diagnostics()
            w._diagnostics.close()
        w._open_diagnostics()
        log = logging.getLogger('prominence.x')
        thread = threading.Thread(target=lambda: log.warning('from a thread'))
        thread.start()
        thread.join()
        view = w._diagnostics.log_view
        self.assertNotIn('from a thread', view.toPlainText())       # queued, not written by the thread
        app.processEvents()
        self.assertEqual(view.toPlainText().count('from a thread'), 1)

    def test_advanced_inputs(self):
        w, conn, cam = self.connected()
        w._open_diagnostics()
        d = w._diagnostics
        d._inputs['camera'].setText(hex(CAM))
        d._read_camera()
        self.assertIn('looks like a camera', d.answer.text())
        d._inputs['camera'].setText('hello')
        d._read_camera()
        self.assertIn('not an address', d.answer.text())
        d._inputs['game_main'].setText('0x1410269F8')
        d._use_game_main()
        self.assertEqual(w._sm.session._bases['game_main'], 0x1410269F8)

    def test_fold_grows_and_shrinks_the_window(self):
        w, conn, cam = self.window()
        app.processEvents()
        small = w.height()
        fold = w.findChild(Fold)
        fold.button.click()
        self.wait(lambda: w.height() > small + 50)
        fold.button.click()
        self.wait(lambda: w.height() <= small + 5)


if __name__ == '__main__':
    unittest.main()
