"""Simulate Orbit and systemd without accessing the desktop."""
import os
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

class OrbitTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        with patch.dict(os.environ, HOME=tmp.name):
            self.fps = runpy.run_path(str(Path(__file__).resolve().parents[1]/'orbit/portal.py'))['fps']
        self.g = self.fps.__globals__
        self.notify = Mock()
        self.g['fps_notify'] = self.notify
        self.key = self.g['FPS']
        self.pending = []
        self.value = '60.0'
        self.count = 1
        self.extra = False
        self.changed = False
        self.g.update(api=self.api, renderer_id=lambda: str(self.count), run=Mock(side_effect=AssertionError))

    def api(self, group, cmd, *args):
        if group == 'status':
            shader = 'other.frag' if self.changed and self.count > 1 else 'wave.frag'
            return dict(readiness='ready', shader=dict(active=shader))
        if cmd == 'get':
            return dict(pending_changes=self.pending, settings={self.key:dict(value=self.value)})
        if cmd == 'set':
            self.assertEqual(args[0], self.key)
            self.target = args[1]
            self.pending = [self.key] + (['extra'] if self.extra else [])
            return dict(pending_changes=[self.key])
        self.assertEqual(cmd, 'apply')
        self.count += 1
        self.value = self.target
        self.pending = []

    def test_roundtrip(self):
        for action in ('status', '60', '30', '60'):
            self.fps(action)
        self.assertEqual((self.count, self.value), (3, '60'))
        self.assertEqual(len(list(self.g['state'].glob('fps-*.json'))), 2)

    def test_cycle(self):
        for expected in ('30', '60'):
            self.fps('cycle')
            self.assertEqual(self.value, expected)
            self.notify.assert_called_with(f'Wallpaper target — {expected} FPS')
        self.assertEqual(self.count, 3)

    def test_cycle_custom_target(self):
        self.value = '45'
        self.assertRaises(RuntimeError, self.fps, 'cycle')
        self.assertFalse(hasattr(self, 'target'))

    def test_cycle_busy(self):
        with self.g['lock']('cycle.lock'):
            self.assertRaises(BlockingIOError, self.fps, 'cycle')
        self.assertEqual(self.count, 1)

    def test_unverified_cycle(self):
        self.changed = True
        self.assertRaises(RuntimeError, self.fps, 'cycle')
        self.notify.assert_not_called()

    def test_explicit_target_quiet(self):
        self.fps('30')
        self.notify.assert_not_called()

    def test_pending(self):
        self.pending = ['other']
        self.assertRaises(RuntimeError, self.fps, '30')
        self.assertEqual(self.pending, ['other'])

    def test_concurrent_edit(self):
        self.extra = True
        self.assertRaises(RuntimeError, self.fps, '30')
        self.assertEqual(self.count, 1)

    def test_shader_changed(self):
        self.changed = True
        self.assertRaises(RuntimeError, self.fps, '30')

    def test_lock(self):
        with self.g['lock']('cycle.lock'):
            self.assertRaises(BlockingIOError, self.fps, '30')

if __name__ == '__main__':
    unittest.main()
