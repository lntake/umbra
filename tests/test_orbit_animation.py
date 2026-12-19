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
        self.g.update(fps_notify=Mock(), run=self.run_command, api=self.api, session=lambda: True, time=Mock())
        self.g['time'].monotonic.return_value = 0
        self.active = True
        self.layer = False
        self.pending = []
        self.surfaces = 3
        self.shader = 'wave.frag'
        self.png('blue')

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

if __name__ == '__main__':
    unittest.main()
