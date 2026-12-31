"""Simulated native layer policy. Also run the existing animation suite."""
import runpy
import os
from unittest.mock import patch
import unittest
from pathlib import Path

def animation_fixture():
    return runpy.run_path(str(Path(__file__).with_name('test_orbit_animation.py')))['Animation']


class Native(unittest.TestCase):
    def multi_setup(self):
        self.names = ['DP-2', 'DP-3', 'HDMI-A-1']
        self.fixture.layer = True
        self.paths = {}
        for name, colour in zip(self.names, ['blue', 'green', 'red']):
            self.fixture.png(colour)
            self.paths[name] = str(self.fixture.path)
        self.fixture.path = 'color:#241738'
        power = self.fixture.policy('power-saver', 'balanced')
        def command(*args):
            if args == ('umbriel', 'layers'):
                return '\n'.join(f'background {service} {name} yes'
                                 for name in self.names
                                 for service in ['noctalia-wallpaper', 'orbit-wallpaper-engine']
                                 if service == 'noctalia-wallpaper' or self.fixture.active)
            if args[2] == 'wallpaper-get' and len(args) == 4:
                return self.paths[args[-1]]
            self.assertNotEqual(args[2], 'config-set')
            return self.fixture.run_command(*args)
        self.g['run'] = command
        return power

    def test_multi_toggle(self):
        self.multi_setup()
        self.fixture.mode('toggle')
        self.g['watcher_start']()
        self.assertFalse(self.fixture.active)
        self.fixture.mode('toggle')
        self.assertTrue(self.fixture.active and self.fixture.layer)
        self.assertFalse(self.g['static_record'].exists())

    def test_multi_power(self):
        power = self.multi_setup()
        power()
        self.assertTrue(self.g['auto_static']())
        power()
        self.assertTrue(self.fixture.active and self.fixture.layer)
        self.assertFalse(self.g['static_record'].exists())

    def test_multi_changed(self):
        power = self.multi_setup()
        power()
        self.paths['DP-3'] = self.paths['DP-2']
        self.assertRaises(RuntimeError, power)
        self.assertFalse(self.fixture.active)

    def test_multi_invalid(self):
        self.multi_setup()
        self.paths['DP-3'] = 'color:#241738'
        self.assertRaises(RuntimeError, self.fixture.mode, 'toggle')
        self.assertTrue(self.fixture.active)
        self.assertFalse(self.g['static_record'].exists())

    def setUp(self):
        fixture = animation_fixture()('test_roundtrip')
        with patch.dict(os.environ, XDG_CONFIG_HOME=''):
            fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture = fixture
        self.g = fixture.g
        self.file = self.g['surface_file']
        self.file.parent.mkdir(parents=True)
        hook = self.g['surface_hook']
        hook.parent.mkdir(parents=True)
        hook.symlink_to(self.g['base'] / hook.name)
        self.names = ['DP-7']
        self.visible = True
        self.g.update(run=self.command, portable_outputs=lambda: self.names)

    def command(self, *args):
        if args == ('umbriel', 'layers'):
            rows = []
            if self.fixture.active and self.visible:
                rows.append('background orbit-wallpaper-engine DP-7 yes')
            if self.fixture.layer and not self.file.exists():
                rows.append('background noctalia-wallpaper DP-7 yes')
            return '\n'.join(rows)
        if args[2] == 'config-reload':
            return 'ok'
        if args[-1] == 'wallpaper.monitor.DP-7.enabled':
            return 'false' if self.file.exists() else 'true'
        return self.fixture.run_command(*args)

    def test_initial_manual_resume_queues_sync_without_hiding_wallpaper(self):
        self.fixture.layer = True
        self.fixture.active = False
        self.fixture.path = 'color:#241738'
        self.fixture.policy('power-saver')
        self.g['login']()
        with patch.dict(self.g,run=unittest.mock.Mock(wraps=self.g['run'])):
            self.g['animation']('toggle')
            self.g['run'].assert_any_call('systemctl','--user','start','--no-block','umbra-orbit-sync.service')
        self.assertTrue(self.g['layer']() and self.fixture.active)
        self.assertFalse(self.g['static_record'].exists())

    def test_first_login_in_power_saver(self):
        self.fixture.layer = True
        self.fixture.active = False
        self.fixture.path = 'color:#241738'
        power = self.fixture.policy('power-saver', 'balanced')
        self.g['login']()
        self.assertTrue(self.g['auto_static']())
        self.assertFalse(self.fixture.active)
        self.fixture.path = 'color:#999999'
        self.assertRaises(RuntimeError, power)
        self.assertFalse(self.fixture.active)
        self.fixture.path = 'color:#241738'
        self.g['profile'] = lambda: 'balanced'
        power()
        self.assertTrue(self.fixture.active)
        self.assertFalse(self.file.exists())
        self.assertFalse(self.g['static_record'].exists())
        self.fixture.png('blue')
        self.g['run'] = self.command
        self.g['take_surface']()
        self.assertTrue(self.file.exists())

    def test_roundtrip(self):
        self.g['take_surface']()
        self.assertTrue(self.fixture.layer)
        self.assertFalse(self.g['layer']())
        self.g['animation']('off')
        self.assertFalse(self.file.exists())
        self.g['animation']('on')
        self.assertTrue(self.fixture.layer)
        self.assertEqual(self.g['owned_surface'](), 'DP-7')

    def test_manual_record_survives_profile_changes(self):
        self.g['take_surface']()
        self.g['animation']('off')
        saved = self.g['static_record'].read_bytes()
        self.g['legacy_watcher_inactive'] = lambda: True
        for profile in ('power-saver', 'balanced'):
            self.g['profile'] = lambda value=profile: value
            self.g['power']()
            self.assertEqual(self.g['static_record'].read_bytes(), saved)
            self.assertFalse(self.fixture.active)
            self.assertFalse(self.file.exists())
            self.assertTrue(self.g['mapped']('DP-7', 'noctalia-wallpaper'))
        self.g['animation']('on')
        self.assertEqual(self.g['owned_surface'](), 'DP-7')
        self.assertFalse(self.g['static_record'].exists())

    def test_exit(self):
        self.g['take_surface']()
        self.fixture.active = False
        self.g['release_surface']()
        self.g['release_surface']()
        self.assertTrue(self.g['layer']())

    def test_foreign(self):
        self.file.write_text('other')
        self.assertRaises(RuntimeError, self.g['release_surface'])
        self.assertEqual(self.file.read_text(), 'other')

    def test_no_renderer(self):
        self.visible = False
        self.g['time'].monotonic.side_effect = [0, 3]
        with self.assertRaisesRegex(RuntimeError, 'Timed out waiting for Orbit background'):
            self.g['take_surface']()
        self.assertFalse(self.file.exists())

    def test_delayed_mapping(self):
        for automatic in (False, True):
            with self.subTest(automatic=automatic):
                self.g['take_surface']()
                self.g['freeze'](automatic=automatic)
                self.g['login_ready'] = lambda: True
                self.visible = False

                def map_frame(delay):
                    self.assertFalse(self.file.exists())
                    self.assertTrue(self.g['static_record'].exists())
                    self.visible = True

                with patch.object(self.g['time'], 'sleep', side_effect=map_frame) as wait:
                    if automatic:
                        self.g['resume_auto']()
                    else:
                        self.g['animation']('on')
                    wait.assert_called_once()
                self.assertEqual(self.g['owned_surface'](), 'DP-7')
                self.assertFalse(self.g['static_record'].exists())

    def test_automatic_mapping_timeout(self):
        self.g['take_surface']()
        self.g['freeze'](automatic=True)
        saved = self.g['static_record'].read_bytes()
        self.g['login_ready'] = lambda: True
        self.visible = False
        self.g['time'].monotonic.side_effect = [0, 0, 1, 3]
        with self.assertRaisesRegex(RuntimeError, 'Orbit background on DP-7'):
            self.g['resume_auto']()
        self.assertFalse(self.fixture.active)
        self.assertFalse(self.file.exists())
        self.assertTrue(self.g['layer']())
        self.assertEqual(self.g['static_record'].read_bytes(), saved)

    def test_multi(self):
        self.names.append('DP-2')
        self.assertRaises(RuntimeError, self.g['take_surface'])
        self.assertFalse(self.file.exists())

    def test_wrong_override(self):
        self.g['run'] = lambda *a: 'true' if a[-1].endswith('DP-7.enabled') else self.command(*a)
        self.assertRaises(RuntimeError, self.g['take_surface'])
        self.assertFalse(self.file.exists())


if __name__ == '__main__':
    unittest.main()
