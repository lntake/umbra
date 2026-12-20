import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import Mock, patch


class Login(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        with patch.dict(os.environ, HOME=tmp.name):
            self.login = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                                            'orbit/portal.py'))['login']
        self.g = self.login.__globals__
        self.calls = []
        self.g.update(session=lambda: True, legacy_watcher_inactive=lambda: True,
                      layer=lambda: False, set_layer=self.calls.append, run=self.command,
                      api=lambda *args: dict(renderer=dict(state='active'), animation='normal',
                          readiness='ready', outputs=dict(active_surfaces=1, count=1)))

    def command(self, *args):
        if args[2] == 'is-active':
            return 'active'
        self.calls.append(args[-1])

    def test_normal(self):
        self.login()
        self.assertEqual(self.calls, [True, self.g['unit'], False, 'umbra-orbit-sync.service'])

    def test_static(self):
        self.g['static_record'].touch()
        self.login()
        self.assertEqual(self.calls, [True])
        self.assertTrue(self.g['static_record'].exists())

    def test_failed_renderer(self):
        self.g['run'] = Mock(side_effect=['active', RuntimeError()])
        self.assertRaises(RuntimeError, self.login)
        self.assertEqual(self.calls, [True, True])

    def test_sync_failure(self):
        self.g['run'] = Mock(side_effect=['active', '', RuntimeError()])
        self.assertRaises(RuntimeError, self.login)
        self.assertEqual(self.calls, [True, False])

    def test_wrong_session(self):
        self.g['session'] = lambda: False
        self.assertRaises(RuntimeError, self.login)
        self.assertFalse(self.calls)

    def test_shell_delay(self):
        self.g['time'] = Mock()
        self.g['time'].monotonic.return_value = 0
        self.g['layer'] = Mock(side_effect=[RuntimeError(), False, False])
        self.login()
        self.g['time'].sleep.assert_called_once()

    def test_timeout(self):
        self.g['time'] = Mock()
        self.g['time'].monotonic.side_effect = [0, 0, 0, 31]
        self.g['login_ready'] = lambda: False
        self.assertRaises(RuntimeError, self.login)
        self.assertEqual(self.calls[-1], True)


if __name__ == '__main__':
    unittest.main()
