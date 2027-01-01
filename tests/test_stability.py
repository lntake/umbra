import json
"""Offline regression tests. No host configuration or services required."""
import contextlib
import fcntl
import io
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class Stability(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        env = patch.dict(os.environ, HOME=tmp.name, XDG_CONFIG_HOME=str(self.home/'.config'),
                         XDG_STATE_HOME=str(self.home/'state'))
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(os.chdir, Path.cwd())

    def load(self, script, name):
        return runpy.run_path(str(ROOT/script))[name]

    def test_first_login_lock(self):
        guard = self.load('session.py', 'guard_session')
        lock = self.home/'session.lock'
        guard.__globals__['lock'] = lock
        fd = guard()
        with self.assertRaises(BlockingIOError):
            guard()
        os.close(fd)
        os.close(guard())
        lock.unlink()
        lock.symlink_to(self.home/'missing')
        with self.assertRaises(OSError):
            guard()
        self.assertFalse(lock.exists())

    def test_fresh_lock(self):
        source = (ROOT/'install.sh').read_text()
        block = source[source.index('exec {installer_fd}'):source.index('changes=$(git status')]
        script = 'set -eu; runtime=$1; die(){ exit 7; }; desktop_route(){ echo "$route"; };\n'
        script += 'route=$2\n' + block

        def run(route):
            return subprocess.run(['bash','-c',script,'test',self.home,route]).returncode
        self.assertEqual(run('fresh'), 0)
        self.assertEqual(run('alongside'), 7)
        fd = os.open(self.home, os.O_DIRECTORY)
        self.addCleanup(os.close, fd)
        fcntl.flock(fd, fcntl.LOCK_EX)
        self.assertEqual(run('fresh'), 7)

    def test_special_file_preserved(self):
        inventory = self.load('session.py', 'inventory')
        os.mkfifo(self.home/'pipe')
        with self.assertRaises(RuntimeError):
            inventory(self.home)

    def test_failed_copy(self):
        copy = self.load('desktop.py', 'copy')
        dest = self.home/'saved'
        dest.write_text('old')
        with patch('os.replace', side_effect=OSError):
            with self.assertRaises(OSError):
                copy(ROOT/'README.md', dest)
        self.assertEqual(dest.read_text(), 'old')
        self.assertEqual(list(self.home.iterdir()), [dest])

    def test_corrupt_backup_stops_before_restore(self):
        install = self.load('desktop.py', 'install')
        g = install.__globals__
        stage = self.home/'stage'
        names = ['umbriel/config.toml', 'umbriel/outputs.toml']
        for folder, text in [(stage, 'after'), (g['cfg'], 'before')]:
            (folder/'umbriel').mkdir(parents=True)
            for name in names:
                (folder/name).write_text(text)
        g['run'] = lambda *a:'fixture'
        install(stage, names)
        backup = g['state']/(g['state']/'latest').read_text()
        (backup/names[1]).write_text('corrupt')
        with self.assertRaisesRegex(SystemExit, 'Backup contents changed'):
            g['rollback']()
        for name in names:
            self.assertEqual((g['cfg']/name).read_text(), 'after')
        (backup/names[1]).write_text('before')
        g['rollback']()
        for name in names:
            self.assertEqual((g['cfg']/name).read_text(), 'before')

    def test_backup_links_and_permissions(self):
        check = self.load('desktop.py', 'check_backup_state')
        state = check.__globals__['state']
        state.mkdir(parents=True)
        state.chmod(0o777)
        with self.assertRaises(SystemExit):
            check()
        state.chmod(0o700)
        (state/'latest').symlink_to(self.home/'missing')
        with self.assertRaises(SystemExit):
            check()
        (state/'latest').unlink()
        state.rmdir()
        state.symlink_to(self.home)
        with self.assertRaises(SystemExit):
            check()

    def test_legacy_snapshot_retention(self):
        sync = self.load('orbit/portal.py', 'sync_image')
        g = sync.__globals__
        state = g['state']
        foreign = state/'orbit-holiday.png'
        foreign.write_bytes(b'private')
        link = state/'orbit-0123456789abcdef.png'
        link.symlink_to(foreign)
        source = self.home/'source'
        g.update(legacy_image=lambda: source, run=lambda *a:'ok')
        for n in range(10):
            source.write_bytes(b'\x89PNG\r\n\x1a\n' + bytes([n])*26000)
            sync()
        self.assertEqual(len(list(state.glob('orbit-*.png'))), 8)
        self.assertTrue(link.is_symlink())
        self.assertEqual(foreign.read_bytes(), b'private')
        target = g['store_snapshot'](source.read_bytes())
        target.unlink()
        target.symlink_to(foreign)
        with self.assertRaises(RuntimeError):
            sync()
        self.assertEqual(foreign.read_bytes(), b'private')

    def test_doctor(self):
        doctor = self.load('doctor.py','diagnose')
        calls = []
        def probe(*args):
            calls.append(args)
            return 'inactive' if 'show' in args else ''
        cfg = self.home/'.config'
        (cfg/'umbriel').mkdir(parents=True)
        (cfg/'umbriel/config.toml').touch()
        (cfg/'noctalia').mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(doctor(self.home,'../bad',probe), 2)
            self.assertFalse(calls)
            self.assertEqual(doctor(self.home,None,probe), 0)
            self.assertEqual(doctor(self.home,None,lambda *a:'failed'), 1)
            (cfg/'umbriel/outputs.toml').write_text('[invalid')
            self.assertEqual(doctor(self.home,None,probe), 1)
            self.assertEqual(doctor(self.home,'umbra-2',probe), 1)
            base = self.home/'.local/share/umbra-2-session'
            base.mkdir(parents=True)
            (base/'manifest.json').write_text('{"slot":"umbra-2"}')
            self.assertEqual(doctor(self.home,'umbra-2',probe), 1)
            (cfg/'umbriel/outputs.toml').unlink()
            cfg.rename(base/'config')
            files = ['config/umbriel/config.toml', 'config/noctalia/config.toml', 'session_graph.py']
            for name in files:
                (base/name).touch()
            rev = runpy.run_path(str(ROOT/'session.py'))['REV']
            (base/'manifest.json').write_text(json.dumps(dict(slot='umbra-2',rev=rev,
                                                       files=dict.fromkeys(files,'a'*64))))
            doctor.__globals__['registration_ok'] = lambda *a:True
            calls.clear()
            self.assertEqual(doctor(self.home,'umbra-2',probe), 0)
            self.assertFalse(any('umbra-orbit-login.service' in a for a in calls))
            self.assertTrue(all('sudo' not in a for a in calls))

    def test_timeout(self):
        query = self.load('doctor.py','query')
        with patch('subprocess.run',side_effect=subprocess.TimeoutExpired('tool',5)):
            self.assertIsNone(query('tool'))
