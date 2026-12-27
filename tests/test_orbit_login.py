import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import Mock, patch


class WallpaperRead(unittest.TestCase):
    def setUp(self):
        import subprocess as sp
        with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, HOME=home):
            self.run_cmd = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                                              'orbit/portal.py'))['run']
        self.cmd = ('noctalia','msg','wallpaper-get','Virtual-1')
        self.busy = sp.CalledProcessError(1,self.cmd,stderr='error: read() failed: Resource temporarily unavailable')
        self.timeout = sp.TimeoutExpired(self.cmd,5)
        self.call = self.enterContext(patch('subprocess.check_output'))
        self.sleep = self.enterContext(patch('time.sleep'))
    def test_readiness_probe(self):
        import io
        g = self.run_cmd.__globals__
        self.call.side_effect = [type(self.busy)(1,self.cmd,stderr='error: noctalia is not running'),
                                 self.busy,self.timeout,'false']
        with patch('sys.stderr',new_callable=io.StringIO) as errors:
            g['login_wait'](g['shell_ready'],'Noctalia IPC')
            self.assertEqual(errors.getvalue(),'')
        self.assertEqual(self.sleep.call_count,3)
        self.assertEqual(self.call.call_args.kwargs['stderr'],g['sp'].PIPE)

    def test_probe_reports_permanent_error(self):
        g = self.run_cmd.__globals__
        self.call.side_effect=type(self.busy)(1,self.cmd,stderr='unknown config key')
        with self.assertRaisesRegex(RuntimeError,'unknown config key'):
            g['login_wait'](g['shell_ready'],'Noctalia IPC', seconds=0)
        self.sleep.assert_not_called()

    def test_first_login_recovers(self):
        self.call.side_effect = [self.busy,self.timeout,'image.png\n']
        self.assertEqual(self.run_cmd(*self.cmd),'image.png')
        self.assertEqual(self.call.call_count,3)
    def test_bounded(self):
        self.call.side_effect = self.busy
        self.assertRaises(type(self.busy),self.run_cmd,*self.cmd)
        self.assertEqual(self.call.call_count,4)
    def test_write_once(self):
        self.call.side_effect = self.busy
        self.assertRaises(type(self.busy),self.run_cmd,'noctalia','msg','wallpaper-set','image.png')
        self.assertEqual(self.call.call_count,1)
    def test_permanent(self):
        self.call.side_effect = type(self.busy)(1,self.cmd,stderr='unknown output')
        self.assertRaises(type(self.busy),self.run_cmd,*self.cmd)
        self.assertEqual(self.call.call_count,1)


class Login(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        with patch.dict(os.environ, HOME=tmp.name):
            self.login = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                                            'orbit/portal.py'))['login']
        self.g = self.login.__globals__
        self.calls = []
        self.g.update(shell_ready=lambda: True, session=lambda: True, legacy_watcher_inactive=lambda: True,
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

    def test_first_native_login_defers_surface_until_sync(self):
        self.g.update(native_surface=lambda:True,owned_surface=lambda:None,layer=lambda:True)
        self.login()
        self.assertEqual(self.calls,[self.g['unit'],'umbra-orbit-sync.service'])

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
        self.g['shell_ready'] = Mock(side_effect=[False, True])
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
