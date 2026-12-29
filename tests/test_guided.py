"""Exercise the actual clean-tree guard and staged files with a fake compositor."""
from pathlib import Path
import tempfile, os, subprocess as sp, tomllib, unittest

root=Path(__file__).resolve().parents[1]
class Guided(unittest.TestCase):
    def trial(self,preset,choices):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home=Path(tmp.name)
        stub=home/'umbriel'
        stub.write_text('#!/bin/sh\nexit 0\n')
        stub.chmod(0o700)
        (home/'noctalia').symlink_to(stub)
        env=dict(os.environ, HOME=str(home),PATH=str(home)+':'+os.environ['PATH'],
                 XDG_CONFIG_HOME=str(home/'cfg'),XDG_STATE_HOME=str(home/'state'))
        for step in ('validate','deploy','deploy'):
            sp.run(['python','-IB','desktop.py',step,'--preset',preset,'--guided',choices],
                cwd=root,env=env,check=True)
        self.assertEqual(tomllib.loads((home/'cfg/umbriel/config.toml').read_text())['layout']['mode'],'dwindle')
        self.assertEqual(len(list((home/'state/umbra-backups').glob('tmp*'))),1)
        return home/'cfg'
    def test_invalid_shell_stops_before_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp)
            for name,code in [('umbriel',0),('noctalia',1)]:
                stub=home/name
                stub.write_text(f'#!/bin/sh\nexit {code}\n')
                stub.chmod(0o700)
            env=dict(os.environ, HOME=tmp,PATH=tmp+':'+os.environ['PATH'],
                     XDG_CONFIG_HOME=str(home/'cfg'),XDG_STATE_HOME=str(home/'state'))
            result=sp.run(['python','-IB','desktop.py','deploy','--preset','standard',
                           '--guided','minimal:us:none:no:no'],cwd=root,env=env,
                          text=True,capture_output=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('noctalia',result.stderr)
            self.assertFalse((home/'cfg').exists())
            self.assertFalse((home/'state').exists())

    def test_personal(self):
        c=self.trial('personal','personal:se:firefox:yes:yes')
        self.assertEqual(tomllib.loads((c/'umbriel/config.toml').read_text())['input']['keyboard']['layout'],'se')
        self.assertEqual(len(tomllib.loads((c/'umbriel/bindings/orbit.toml').read_text())['keybinds']),3)
        self.assertIn('ocr',(c/'umbriel/bindings/personal.toml').read_text())
        self.assertIn('Alacritty',(c/'noctalia/96-umbra-desktop.toml').read_text())
    def test_community(self):
        c=self.trial('personal','personal:se:firefox:yes:yes:auto:cat,notes')
        d=tomllib.loads((c/'noctalia/96-umbra-desktop.toml').read_text())
        self.assertEqual(d['plugins']['enabled'],['dotnetrob/cat','ahmedhossamdev/sticky-notes'])
        self.assertNotIn('umbra_todo',d['widget'])
    def test_minimal(self):
        c=self.trial('personal','minimal:us:none:no:no')
        self.assertFalse((c/'umbriel/bindings/orbit.toml').exists())
        self.assertFalse((c/'noctalia/96-umbra-desktop.toml').exists())
        self.assertNotIn('bindings/orbit.toml',(c/'umbriel/config.toml').read_text())
        keys=(c/'umbriel/bindings/personal.toml').read_text()
        self.assertNotIn('xdg-settings',keys)
        self.assertNotIn('ocr',keys)
    def test_static_login(self):
        c=self.trial('standard','minimal:us:none:no:no:once')
        self.assertIn('static-greeter',(c/'umbriel/config.toml').read_text())
        d=tomllib.loads((c/'noctalia/95-umbra-appearance.toml').read_text())
        self.assertEqual(d['lockscreen'],dict(wallpaper='',blurred_desktop=False,transition=['fade'],transition_duration=300))
        self.assertEqual(d['wallpaper']['default']['path'],'color:#241738')
    def test_static(self):
        c=self.trial('standard','recommended:us:chromium:no:no')
        desktop=tomllib.loads((c/'noctalia/96-umbra-desktop.toml').read_text())
        self.assertIs(desktop['widget']['audio_visualizer']['show_when_idle'],True)
        self.assertNotIn('[plugins]',(c/'noctalia/96-umbra-desktop.toml').read_text())
        self.assertIn('kitty',(c/'noctalia/96-umbra-desktop.toml').read_text())
        self.assertFalse((c/'umbriel/bindings/orbit.toml').exists())
if __name__=='__main__': unittest.main()
