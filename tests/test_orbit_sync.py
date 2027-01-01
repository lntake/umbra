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
        env = patch.dict(os.environ, NOCTALIA_STATE_HOME=str(home/'state'))
        env.start()
        self.addCleanup(env.stop)
        self.settings = home/'state/noctalia/settings.toml'
        self.settings.parent.mkdir(parents=True)
        self.settings.write_text('[wallpaper.default]\npath = "original"')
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

    def test_rotation_and_reconnect(self):
        self.names = ['DP-2', 'DP-3', 'HDMI-A-1']
        for frame in range(12):
            old = dict(self.wallpapers)
            for name in self.names:
                self.png(name, (frame+1, 50, 90, 255))
            self.sync()
            for name in self.names:
                self.assertEqual(self.g['wallpaper'](name), self.wallpapers[name])
                if old:
                    self.assertTrue(Path(old[name]).exists())
        self.assertEqual(len(self.live()), 6)
        disconnected = Path(self.wallpapers[self.names.pop()])
        for color in ('red', 'green', 'blue'):
            self.png('DP-2', color)
            self.sync()
        self.assertTrue(disconnected.exists())
        self.names.append('HDMI-A-1')
        self.sync()
        self.assertEqual(self.g['wallpaper']('HDMI-A-1'), str(disconnected))
        self.assertEqual(len(self.live()), 6)

    def test_protect_default_and_saved_monitor(self):
        self.sync()
        first = Path(self.default)
        self.names.append('DP-2')
        self.png('DP-2', 'red')
        self.png('eDP-1', 'red')
        self.sync()
        saved = Path(self.wallpapers['eDP-1'])
        self.settings.write_text('[wallpaper.monitors.DP-9]\npath = '+json.dumps(str(saved)))
        for color in ('green', 'yellow', 'purple'):
            self.png('eDP-1', color)
            self.sync()
        self.assertTrue(first.exists())
        self.assertTrue(saved.exists())

    def test_preserve_unmanaged_files(self):
        self.sync()
        first = Path(self.default)
        first.write_bytes(b'edited')
        link = first.with_name(self.g['live_prefix']('eDP-1')+'a'*16+'.png')
        link.symlink_to(first)
        old = self.g['store_snapshot'](b'legacy')
        for color in ('red', 'green', 'yellow'):
            self.png('eDP-1', color)
            self.sync()
        self.assertTrue(link.is_symlink())
        self.assertEqual(first.read_bytes(), b'edited')
        self.assertEqual(old.read_bytes(), b'legacy')

    def test_missing_settings_or_failed_assignment_preserves_history(self):
        self.sync()
        self.settings.unlink()
        for color in ('red', 'green'):
            self.png('eDP-1', color)
            self.sync()
        self.assertEqual(len(self.live()), 3)
        self.settings.write_text('[wallpaper.default]\npath = "original"')
        self.png('eDP-1', 'yellow')
        def reject(*args):
            if args[2] == 'wallpaper-set':
                raise RuntimeError('failed')
            return self.run_command(*args)
        self.g['run'] = reject
        with self.assertRaises(RuntimeError):
            self.sync()
        self.assertEqual(len(self.live()), 4)

    def test_cleanup_probe_failure_still_requests_greeter(self):
        with patch.dict(self.g, prune_snapshots=unittest.mock.Mock(side_effect=OSError),
                        request_greeter=unittest.mock.Mock()):
            self.sync()
            self.g['request_greeter'].assert_called_once()
            self.assertTrue(Path(self.default).exists())

    def live(self):
        return list(self.g['state'].glob('orbit-live-*.png'))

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
