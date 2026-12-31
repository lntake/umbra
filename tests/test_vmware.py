import os
from pathlib import Path
import pty
import subprocess
import tempfile
import unittest


class VMwareInstaller(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        source = (Path(__file__).resolve().parents[1] / 'install.sh').read_text()
        # Stop before real fresh preflight and replace the alongside dispatcher.
        prefix, marker, _ = source.partition('stage=preflight')
        self.assertTrue(marker)
        prefix = prefix.replace('/usr/bin/python', str(self.root / 'python'))
        (self.root / 'install.sh').write_text(prefix + 'echo fresh-start\n')
        (self.root / 'desktop-route.sh').write_text(
            'desktop_route() { echo "$ROUTE"; }\n'
            'systemd-detect-virt() { [[ $1 == --vm ]] || exit 2; echo "$VM"; [[ $VM != none ]]; }\n')
        stub = self.root / 'python'
        stub.write_text('#!/bin/sh\necho "dispatch $*"\n')
        stub.chmod(0o755)

    def invoke(self, route, *args, vm='vmware', answer=None):
        env = dict(os.environ, PATH=f'{self.root}:/usr/bin:/bin', ROUTE=route, VM=vm)
        with tempfile.TemporaryFile() as stream:
            if answer is None:
                stream.write(b'yes\n')
                stream.seek(0)
            else:
                master, stream = pty.openpty()
                self.addCleanup(os.close, master)
                self.addCleanup(os.close, stream)
                os.write(master, answer)
            return subprocess.run(['bash', 'install.sh', *args], cwd=self.root, env=env,
                                  stdin=stream, text=True, capture_output=True, timeout=4)

    def test_decisions(self):
        for route, expected in [('fresh', 'fresh-start'), ('alongside', 'dispatch')]:
            for answer in (None, b'\n', b'n\n', b'other\n', b'\x04'):
                result = self.invoke(route, answer=answer)
                self.assertEqual(result.returncode, 1)
                self.assertIn('VMware detected', result.stderr)
                self.assertNotIn(expected, result.stdout)
            for answer in (b'y\n', b'YES\n'):
                result = self.invoke(route, 'install', answer=answer)
                self.assertEqual(result.returncode, 0)
                self.assertIn(expected, result.stdout)
            for vm in ('none', 'kvm'):
                result = self.invoke(route, vm=vm)
                self.assertIn(expected, result.stdout)
                self.assertNotIn('VMware', result.stderr)

    def test_planning_and_maintenance(self):
        for route in ('fresh', 'alongside'):
            result = self.invoke(route, '--plan')
            self.assertEqual(result.returncode, 0)
            self.assertIn('VMware detected', result.stderr)
            self.assertNotIn('fresh-start', result.stdout)
        for option in ('--status', '--verify', '--uninstall', '--orbit'):
            result = self.invoke('alongside', option, 'umbra')
            self.assertIn(option, result.stdout)
            self.assertNotIn('VMware', result.stderr)

    def test_missing_python_plan(self):
        (self.root/'python').unlink()
        (self.root/'session-deps.sh').write_text('echo "$1 $2"\n')
        result = self.invoke('alongside','--plan',vm='none')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('plan bootstrap', result.stdout)
        self.assertIn('plan standard', result.stdout)
        self.assertNotIn('install bootstrap', result.stdout)
