"""Offline checks for the embedded writer. No sudo, live policy or user state."""
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import tomllib
import unittest

SCRIPT = Path(__file__).resolve().parents[1]/'integrations/helium/umbra-helium.py'
API = runpy.run_path(str(SCRIPT))

class ThemeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root/'policy.json'
        # Model only this private directory as the policy root.
        code = API['HELPER'].replace(str(API['P']), str(self.path))
        code = code.replace('reversed(p.parents)', '[p.parent]')
        code = code.replace('or s.st_uid or', 'or s.st_uid != os.getuid() or')
        self.tool = self.root/'writer.py'
        self.tool.write_text(code)

    def invoke(self, *args):
        return subprocess.run([sys.executable,'-IS',self.tool,*args],
                              capture_output=True,timeout=5).returncode

    def test_fragment(self):
        spec = tomllib.loads(API['fragment'])['theme']['templates']['user']['umbra_helium']
        self.assertIn(API['token'],spec['post_hook'])
        self.assertFalse(spec['hook_async'])

    def test_colours(self):
        self.assertEqual(self.invoke('caCdFf'),0)
        self.assertEqual(self.path.read_text(),'{"BrowserThemeColor":"#cacdff"}\n')
        before = self.path.stat().st_ino
        self.assertEqual(self.invoke('CACDFF'),0)
        self.assertEqual(self.path.stat().st_ino,before)
        self.assertEqual(self.invoke('ff8800'),0)
        self.assertEqual(self.path.read_text(),'{"BrowserThemeColor":"#ff8800"}\n')

    def test_invalid(self):
        for args in [(),('abcdef','extra'),('abc',),('#ffffff',),('123456\n',),
                     ('fffFFF;id',),('000000","Other":1',),('Ａ12345',)]:
            self.assertNotEqual(self.invoke(*args),0)
        self.assertFalse(self.path.exists())

    def test_preserve(self):
        self.path.write_text('{"Other":1}')
        self.assertNotEqual(self.invoke('abcdef'),0)
        self.assertEqual(self.path.read_text(),'{"Other":1}')
        self.path.unlink()
        self.path.symlink_to(self.root/'missing')
        self.assertNotEqual(self.invoke('abcdef'),0)
        self.assertTrue(self.path.is_symlink())

if __name__ == '__main__':
    unittest.main()
