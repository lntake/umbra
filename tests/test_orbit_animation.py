import hashlib
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import Mock, patch
from PIL import Image

class Animation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        with patch.dict(os.environ, HOME=tmp.name, XDG_CURRENT_DESKTOP='umbriel'):
            self.mode = runpy.run_path(str(Path(__file__).resolve().parents[1]/'orbit/portal.py'))['animation']
        self.g = self.mode.__globals__
        self.g.update(shell_ready=lambda: True, fps_notify=Mock(), run=self.run_command, api=self.api, session=lambda: True, time=Mock())
        self.g['time'].monotonic.return_value = 0
        self.active = True
        self.layer = False
        self.pending = []
        self.surfaces = 3
        self.shader = 'wave.frag'
        self.png('blue')

    def test_legacy_selection(self):
        self.g.update(portable_outputs=lambda: ['A', 'B'], cfg=self.g['home']/'.config')
        layout=self.g['cfg']/'umbriel/outputs.toml'
        layout.parent.mkdir(parents=True)
        layout.write_text('[general]\nxwayland_primary_output="B"')
        with patch.dict(os.environ, UMBRA_ORBIT_OUTPUT=''):
            self.assertEqual(self.g['legacy_image']().name, 'B.png')
            os.environ['UMBRA_ORBIT_OUTPUT']='A'
            self.assertEqual(self.g['legacy_image']().name, 'A.png')
            self.g['portable_outputs']=lambda: ['B']
            self.assertEqual(self.g['legacy_image']().name, 'B.png')

    def test_legacy_links(self):
        self.g.update(cfg=self.g['home']/'.config',run=Mock(),sp=Mock())
        self.g['activate']()
        self.g['activate']()
        self.assertEqual(self.g['legacy_dir'].resolve(), self.g['base'])
        self.g['detach']()
        self.assertFalse(self.g['legacy_dir'].is_symlink())

    def png(self, color):
        p = self.g['state'] / 'image.png'
        Image.new('RGB', (32, 32), color).save(p)
        self.path = p.rename(p.with_name('orbit-'+hashlib.sha256(p.read_bytes()).hexdigest()[:16]+'.png'))

    def run_command(self, *args):
        op = args[2]
        if op == 'wallpaper-get': return str(self.path)
        if op == 'config-get':
            return '3500.0' if args[-1].endswith('duration') else str(self.layer).lower()
        if op == 'config-set': self.layer = args[-1] == 'true'
        elif op == 'show': return 'active' if self.active else 'inactive'
        elif op == 'start': self.active = True
        elif op == 'stop':
            self.assertTrue(self.layer)
            self.active = False
        else: self.fail(args)

    def api(self, group, *args):
        if group == 'config':
            return dict(settings={self.g['FPS']:dict(value='60')}, pending_changes=self.pending)
        return dict(outputs=dict(count=3,active_surfaces=self.surfaces),
                    readiness='ready', shader=dict(active=self.shader))

    def test_roundtrip(self):
        self.mode('toggle')
        self.assertEqual((self.active,self.layer),(False,True))
        self.g['fps_notify'].assert_called_once_with('Wallpaper animation off')
        self.g['watcher_start']()
        self.g['sync']()
        self.assertFalse(self.active)
        self.assertRaises(RuntimeError,self.g['fps'],'cycle')
        self.assertRaises(RuntimeError,self.g['cycle'],1)
        self.mode('toggle')
        self.assertEqual((self.active,self.layer),(True,False))
        self.assertFalse(self.g['static_record'].exists())

        self.g['fps_notify'].assert_called_with('Wallpaper animation on')

    def test_watcher_waits(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event
        entered = Event()
        sync = Mock()
        self.g['sync_image'] = sync
        def worker():
            entered.set()
            self.g['sync'](wait=True)
        with ThreadPoolExecutor(max_workers=1) as pool:
            with self.g['lock']('cycle.lock'):
                task = pool.submit(worker)
                self.assertTrue(entered.wait(2))
                self.assertRaises(BlockingIOError, self.mode, 'toggle')
                sync.assert_not_called()
            task.result(timeout=2)
        sync.assert_called_once()

    def test_manual_quiet(self):
        self.mode('off')
        self.mode('on')
        self.g['fps_notify'].assert_not_called()

    def test_pending(self):
        self.pending = ['other']
        self.assertRaises(RuntimeError,self.mode,'off')
        self.assertTrue(self.active)

    def test_black(self):
        self.png('black')
        self.assertRaises(RuntimeError,self.mode,'off')
        self.assertFalse(self.layer)

    def test_corrupt(self):
        self.path.write_bytes(b'broken')
        self.assertRaises(RuntimeError,self.mode,'off')
        self.assertTrue(self.active)

    def test_partial_resume(self):
        self.mode('off')
        self.surfaces = 2
        self.g['time'].monotonic.side_effect = [0,76]
        self.assertRaises(RuntimeError,self.mode,'on')
        self.assertTrue(self.layer and self.g['static_record'].exists())

    def test_changed_shader(self):
        self.mode('off')
        self.shader = 'other.frag'
        self.assertRaises(RuntimeError,self.mode,'on')
        self.assertTrue(self.layer)

    def test_failed_stop(self):
        def fail(*args):
            if args[2] == 'stop': raise RuntimeError('failed stop')
            return self.run_command(*args)
        self.g['run'] = fail
        self.assertRaises(RuntimeError,self.mode,'off')
        self.assertTrue(self.active and not self.layer)

    def policy(self, *profiles):
        def command(*args):
            if args[2] == 'is-active':
                return 'active'
            if args[-1] == 'umbra-orbit-sync.service':
                return
            return self.run_command(*args)
        self.g.update(run=command, profile=Mock(side_effect=profiles),
                      legacy_watcher_inactive=lambda: True, login_ready=lambda: True)
        return self.g['power']

    def test_power_roundtrip(self):
        power = self.policy('power-saver', 'power-saver', None, 'performance', 'balanced')
        power()
        power()
        power()
        self.assertTrue(self.g['auto_static']() and self.layer and not self.active)
        power()
        power()
        self.assertTrue(self.active and not self.layer and not self.g['static_record'].exists())

    def test_power_manual(self):
        power = self.policy('power-saver', 'balanced')
        self.mode('off')
        power()
        power()
        self.assertTrue(self.layer and not self.active and not self.g['auto_static']())

    def test_power_takeover(self):
        power = self.policy('power-saver', 'balanced')
        power()
        self.mode('off')
        power()
        self.assertTrue(self.layer and not self.active and not self.g['auto_static']())

    def test_power_cold_login(self):
        self.active = False
        self.policy('power-saver', 'balanced')
        self.g['login']()
        self.assertTrue(self.g['auto_static']() and self.layer and not self.active)
        self.g['login']()
        self.assertTrue(self.active and not self.layer)

    def test_power_pending(self):
        power = self.policy('power-saver', 'balanced')
        power()
        self.pending = ['edit']
        self.assertRaises(RuntimeError, power)
        self.assertFalse(self.active)

    def test_power_changed_image(self):
        power = self.policy('power-saver', 'balanced')
        power()
        self.png('red')
        self.assertRaises(RuntimeError, power)
        self.assertFalse(self.active)

    def test_power_opt_in(self):
        g = self.g
        g['cfg'] = g['state']
        with patch.object(g['sp'], 'check_output', return_value='balanced') as read:
            self.assertIsNone(g['profile']())
            read.assert_not_called()
            link = g['cfg'] / 'noctalia/97-umbra-orbit-power.toml'
            link.parent.mkdir()
            link.symlink_to(g['base'] / link.name)
            self.assertEqual(g['profile'](), 'balanced')
            read.side_effect = FileNotFoundError()
            self.assertIsNone(g['profile']())

    def test_power_reads_after_lock(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event
        power = self.policy()
        original = self.g['lock']
        entered = Event()
        current = 'power-saver'
        def acquire(*args, **kwargs):
            entered.set()
            return original(*args, **kwargs)
        self.g.update(lock=acquire, profile=lambda: current)
        with ThreadPoolExecutor(1) as pool:
            with original('cycle.lock'):
                future = pool.submit(power)
                self.assertTrue(entered.wait(2))
                current = 'balanced'
            future.result(timeout=3)
        self.assertTrue(self.active and not self.layer)

if __name__ == '__main__':
    unittest.main()
