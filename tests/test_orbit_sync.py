"""Isolated portable Orbit snapshot synchronization tests."""
import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image


class PortableSync(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        with patch.dict(os.environ, HOME=str(home), XDG_CURRENT_DESKTOP='umbriel'):
            self.sync = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                                          'orbit/portal.py'))['sync_portable']
        self.g = self.sync.__globals__
        self.g.update(run=self.run_command, api=self.api, renderer_id=lambda: 'invocation',
                      service_state=lambda: self.active, session=lambda: True,
                      legacy_watcher_inactive=lambda: True)
        self.active = 'active'
        self.animation = 'normal'
        self.ready = True
        self.names = ['eDP-1']
        self.default = '/original.png'
        self.wallpapers = {}
        self.sets = []
        self.cache = home / '.cache/orbit-wallpaper-engine'
        self.cache.mkdir(parents=True)
        self.png('eDP-1', 'blue')

    def png(self, name, color):
        path = self.cache / (name + '.png')
        temp = path.with_suffix('.tmp')
        Image.new('RGBA', (32, 32), color).save(temp, format='PNG')
        temp.replace(path)

    def api(self, *args):
        self.assertEqual(args, ('status', '--json'))
        return dict(renderer=dict(state=self.active),
                    readiness='ready' if self.ready else 'starting',
                    animation=self.animation,
                    outputs=dict(count=len(self.names), active_surfaces=len(self.names)))

    def run_command(self, *args):
        if args == ('umbriel', 'outputs', '--json'):
            return json.dumps([dict(name=name, enabled=True) for name in self.names] +
                              [dict(name='disabled', enabled=False)])
        self.assertEqual(args[:2], ('noctalia', 'msg'))
        if args[2] == 'wallpaper-get':
            return self.wallpapers.get(args[3], self.default) if len(args) == 4 else self.default
        self.assertEqual(args[2], 'wallpaper-set')
        self.sets.append(args[3:])
        if len(args) == 4:
            self.default = args[3]
            self.wallpapers = {name: self.default for name in self.names}
        else:
            self.wallpapers[args[3]] = args[4]
        return 'ok'

    def test_roundtrip_dedup_and_replace(self):
        self.sync()
        first = Path(self.default)
        self.assertEqual(first.read_bytes(), (self.cache / 'eDP-1.png').read_bytes())
        self.sync()
        self.assertEqual(len(self.sets), 1)
        self.png('eDP-1', 'red')
        self.sync()
        self.assertEqual(len(self.sets), 2)
        self.assertNotEqual(first, Path(self.default))
        self.assertTrue(first.exists())

    def test_multi_output_preserves_default_and_ignores_focus(self):
        self.names = ['HDMI-A-1', 'eDP-1']
        self.png('HDMI-A-1', 'green')
        self.sync()
        self.assertEqual(self.default, '/original.png')
        self.assertEqual([x[0] for x in self.sets], ['HDMI-A-1', 'eDP-1'])
        self.names.reverse()
        self.sync()
        self.assertEqual(len(self.sets), 2)

    def test_missing_output_leaves_all_wallpapers(self):
        self.names.append('DP-2')
        self.sync()
        self.assertEqual(self.sets, [])

    def test_bad_snapshot(self):
        for color in ('black', (0, 0, 255, 0)):
            self.png('eDP-1', color)
            self.sync()
        (self.cache / 'eDP-1.png').write_bytes(b'broken')
        self.sync()
        self.assertEqual(self.sets, [])

    def test_not_ready_or_exiting(self):
        self.ready = False
        self.sync()
        self.ready = True
        for self.animation in ('exit', 'hidden', 'unknown'):
            self.sync()
        self.assertEqual(self.sets, [])

    def test_intro_syncs_once_before_normal(self):
        self.animation = 'intro'
        self.sync()
        self.assertEqual(len(self.sets), 1)
        self.animation = 'normal'
        self.sync()
        self.assertEqual(len(self.sets), 1)

    def test_black_intro_keeps_previous_selection(self):
        self.animation = 'intro'
        self.png('eDP-1', 'black')
        self.sync()
        self.assertEqual(self.sets, [])

    def test_static_or_stopped(self):
        self.g['static_record'].touch()
        self.sync()
        self.g['static_record'].unlink()
        self.active = 'inactive'
        self.sync()
        self.assertEqual(self.sets, [])

    def test_changed_invocation(self):
        calls = iter(['first', 'second'])
        self.g['renderer_id'] = lambda: next(calls)
        self.sync()
        self.assertEqual(self.sets, [])

    def test_legacy_watcher_conflict(self):
        self.g['legacy_watcher_inactive'] = lambda: False
        self.assertRaises(RuntimeError, self.sync)
        self.assertEqual(self.sets, [])

    def test_unsafe_connector(self):
        self.names = ['../escape']
        self.assertRaises(RuntimeError, self.sync)
        self.assertEqual(self.sets, [])


if __name__ == '__main__':
    unittest.main()
