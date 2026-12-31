"""Offline updates and missing alongside plugins."""
from pathlib import Path
import runpy, subprocess as sp, tempfile, unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]

class SessionPlugins(unittest.TestCase):
    def setUp(self):
        self.api=runpy.run_path(str(ROOT/'session_appearance.py'))['shell'].__globals__
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.plugin=self.root/'umbriel-keybinds'
        self.plugin.mkdir()
        self.meta=self.plugin/'plugin.toml'
        self.ident='soul/umbriel-keybinds'
        self.meta.write_text('id="soul/umbriel-keybinds"\nversion="12.3.4"\n[[widget]]\nid="bar"\n'
                             '[[panel]]\nsetting=[{key="config_path"},{key="scan_includes"}]')
        self.check=self.api['compatible_plugin']

    def test_new_version_and_invalid_hooks(self):
        with patch.object(sp,'run',return_value=sp.CompletedProcess([],0,'','')) as cmd:
            self.assertTrue(self.check(self.plugin,self.ident,'bar'))
            self.assertFalse(self.check(self.plugin,'other/umbriel-keybinds','bar'))
            self.assertFalse(self.check(self.plugin,self.ident,'wrong'))
            cmd.return_value.stderr='ignoring plugin: unsupported API'
            self.assertFalse(self.check(self.plugin,self.ident,'bar'))
            cmd.reset_mock()
            self.meta.write_text(self.meta.read_text().replace('config_path','removed'))
            self.assertFalse(self.check(self.plugin,self.ident,'bar'))
            cmd.assert_not_called()

    def test_no_download_on_opt_out(self):
        with patch('builtins.input',side_effect=['n','n','n']):
            self.assertEqual(runpy.run_path(str(ROOT/'session.py'))['choose_plugins'](),[])

    def test_missing_download_and_offline(self):
        def git(*args):
            sp.run(['git','-C',self.root,*args],check=True)
        git('init','-q','-b','main')
        git('add','umbriel-keybinds')
        git('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','plugin')
        self.api['COMMUNITY']=str(self.root)
        self.api['compatible_plugin']=lambda source,ident,widget: True
        dest=self.root/'installed'
        self.api['fetch_recommended'](dest,{'umbriel-keybinds':(self.ident,'bar')})
        self.assertEqual((dest/self.plugin.name/'plugin.toml').read_bytes(),self.meta.read_bytes())
        with patch.object(sp,'run',side_effect=sp.CalledProcessError(1,'git')):
            self.api['fetch_recommended'](dest,{'umbriel-settings':('0rz0rz0rz/umbriel-settings','settings')})
        self.assertFalse((dest/'umbriel-settings').exists())
