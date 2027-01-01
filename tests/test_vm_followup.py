import json
"""VM regressions using local sockets and simulated graphics metadata."""
import io
import os
import runpy
import stat
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class Desktop(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.rt = Path(tmp.name)
        self.profile = self.rt/'profile'
        self.resolve = runpy.run_path(str(ROOT/'session.py'))['desktop_variables']
        self.env = {'NOCTALIA_'+k.upper()+'_HOME': str(self.profile/k)
                    for k in ('config','data','state')}
        self.env.update(WAYLAND_DISPLAY='wayland-0', DISPLAY=':0', LD_PRELOAD='ignored',
                        UMBRIEL_SOCKET=str(self.rt/'umbriel-wayland-0.sock'))
        for name in ['wayland-0', 'umbriel-wayland-0.sock']:
            os.mknod(self.rt/name, stat.S_IFSOCK | 0o600)

    def test_only_desktop_sockets(self):
        self.assertEqual(self.resolve([self.env], self.profile, self.rt),
                         {k:self.env[k] for k in ('WAYLAND_DISPLAY','UMBRIEL_SOCKET')})

    def test_ambiguous_or_missing(self):
        for entries in [[], [self.env, self.env]]:
            with self.assertRaises(RuntimeError):
                self.resolve(entries, self.profile, self.rt)

    def test_wrong_profile(self):
        with self.assertRaises(RuntimeError):
            self.resolve([self.env], self.rt/'other', self.rt)

    def test_invalid_sockets(self):
        (self.rt/'link').symlink_to(self.rt/'wayland-0')
        for change in [dict(WAYLAND_DISPLAY='../wayland-0'), dict(UMBRIEL_SOCKET='/tmp/sock'),
                       dict(UMBRIEL_SOCKET=str(self.rt/'link')), dict(WAYLAND_DISPLAY='wayland-8')]:
            with self.assertRaises(RuntimeError):
                self.resolve([self.env | change], self.profile, self.rt)

    def test_ssh_discovery(self):
        fn = self.resolve.__globals__['connect_desktop']
        proc = self.rt/'proc/123'
        proc.mkdir(parents=True)
        (proc/'comm').write_text('noctalia')
        (proc/'environ').write_bytes(b'\0'.join(os.fsencode(k+'='+v) for k,v in self.env.items()))
        (proc/'cmdline').write_bytes(os.fsencode(self.profile/'config/umbriel/config.toml'))
        fn.__globals__.update(P=self.profile,rt=self.rt,ctl=lambda *a:'123',
                              present=lambda p:True,Path=lambda p:self.rt/'proc' if p=='/proc' else Path(p))
        with patch.dict(os.environ,SSH_CONNECTION='fixture',DISPLAY='localhost:10',WAYLAND_DISPLAY='stale'):
            fn()
            self.assertEqual(os.environ['WAYLAND_DISPLAY'],'wayland-0')
            self.assertEqual(os.environ['DISPLAY'],'localhost:10')
            (proc/'cmdline').write_bytes(b'other')
            with self.assertRaises(RuntimeError):
                fn()

    def test_dependency_failure(self):
        fn = self.resolve.__globals__['install_requirements']
        with patch('subprocess.run',return_value=subprocess.CompletedProcess([],1)):
            with self.assertRaisesRegex(RuntimeError,'No new session registered'):
                fn('orbit','python-pillow')


class Graphics(unittest.TestCase):
    def test_qxl_only(self):
        source = (ROOT/'install.sh').read_text()
        block = source[source.index('for card in /sys'):source.index('if [[ $(systemd-detect-virt')]
        with tempfile.TemporaryDirectory() as tmp:
            card = Path(tmp)/'card1/device'
            card.mkdir(parents=True)
            for driver in ['qxl','virtio_gpu','amdgpu']:
                (card/'uevent').write_text('DRIVER='+driver+'\n')
                result = subprocess.run(['bash','-ec',block.replace('/sys/class/drm',tmp)],
                                        capture_output=True,text=True,check=True)
                self.assertEqual('QXL detected' in result.stderr, driver=='qxl')

    def test_renderer(self):
        advice = runpy.run_path(str(ROOT/'doctor.py'))['renderer_advice']
        for log,expected in [('GL renderer: llvmpipe (LLVM)','static wallpaper'),
                             ('Software rendering detected\nFailed to initialize EGL','VirtIO-GPU'),
                             ('GL renderer: AMD Radeon','')]:
            output = io.StringIO()
            with redirect_stdout(output):
                advice(lambda *a:'a'*32 if 'show' in a else log)
            if expected:
                self.assertIn(expected, output.getvalue())
            else:
                self.assertEqual(output.getvalue(),'')

    def test_private_orbit_unit(self):
        doctor = runpy.run_path(str(ROOT/'doctor.py'))['diagnose']
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            base = Path(tmp)/'.local/share/umbra-2-session'
            for folder in ['config/noctalia','config/umbriel','orbit']:
                (base/folder).mkdir(parents=True)
            (base/'config/umbriel/config.toml').touch()
            (base/'orbit/session_orbit.py').touch()
            files = ['config/umbriel/config.toml', 'config/noctalia/config.toml', 'session_graph.py']
            for name in files:
                (base/name).touch()
            rev = runpy.run_path(str(ROOT/'session.py'))['REV']
            (base/'manifest.json').write_text(json.dumps(dict(slot='umbra-2',rev=rev,
                                                       files=dict.fromkeys(files,'a'*64))))
            doctor.__globals__['registration_ok'] = lambda *a:True
            def probe(*args):
                return 'failed' if 'umbra-2-session-orbit.service' in args else 'inactive'
            self.assertEqual(doctor(Path(tmp),'umbra-2',probe),1)
            (base/'orbit/session_orbit.py').unlink()
            self.assertEqual(doctor(Path(tmp),'umbra-2',probe),0)
