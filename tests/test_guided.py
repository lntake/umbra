"""Exercise the actual clean-tree guard and staged files with a fake compositor."""
from pathlib import Path
import tempfile, os, subprocess as sp, tomllib, unittest

root=Path(__file__).resolve().parents[1]
class Guided(unittest.TestCase):
    def trial(self,preset,choices,existing=None):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home=Path(tmp.name)
        if existing:
            path=home/'cfg'/existing
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text('# custom')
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
        if preset == 'personal' and existing != 'kitty/kitty.conf':
            self.assertFalse((home/'cfg/kitty/kitty.conf').exists())
        elif existing != 'kitty/kitty.conf':
            self.assertIn('fastfetch;', (home/'cfg/kitty/kitty.conf').read_text())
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

    def test_layout_matrix(self):
        for preset in ('standard','personal'):
            for layout in ('us','se'):
                with self.subTest(preset=preset,layout=layout):
                    c=self.trial(preset,f'recommended:{layout}:firefox:no:no')
                    cfg=tomllib.loads((c/'umbriel/config.toml').read_text())
                    self.assertEqual(cfg['input']['keyboard']['layout'],layout)
                    keys=tomllib.loads((c/f'umbriel/bindings/{preset}.toml').read_text())['keybinds']
                    inc='plus' if layout=='se' else 'Equal'
                    dec='0' if (preset,layout)==('personal','se') else 'Minus'
                    step='0.05' if preset=='personal' else '0.02'
                    for mod,axis in [('Mod+','primary'),('Mod+Ctrl+','secondary')]:
                        for symbol,sign in [(inc,'+'),(dec,'-')]:
                            self.assertEqual(keys[mod+symbol],f'window-modify-{axis}-extent {sign}{step}')
                    self.assertEqual(keys['Mod+Ctrl+WheelUp'],'zoom-in')
                    self.assertEqual(keys['Mod+Ctrl+WheelDown'],'zoom-out')
                    workspace='Mod+0' if preset=='standard' else 'Mod+Alt+0'
                    self.assertEqual(keys[workspace],'workspace-switch --index 10')
                    self.assertEqual(keys['Mod+Shift+0'],'window-move-to-workspace --index 10')
                    shell=tomllib.loads((c/'noctalia/95-umbra-appearance.toml').read_text())
                    self.assertIs(shell['notification']['follow_focused_output'],True)
                    self.assertEqual(shell['osd'],dict(follow_focused_output=True,kinds=dict(media=False,media_volume=False)))

    def test_orbit_keeps_rotation_before_shader_downloads(self):
        path = 'bindings/orbit.toml'
        template = (root/'umbriel/portable'/path).read_bytes()
        for preset in ('standard', 'personal'):
            with self.subTest(preset=preset):
                c = self.trial(preset, 'recommended:us:firefox:yes:no')
                config = tomllib.loads((c/'umbriel/config.toml').read_text())
                self.assertIn(path, config['include']['optional']['files'])
                self.assertEqual((c/'umbriel'/path).read_bytes(), template)

    def test_personal(self):
        c=self.trial('personal','personal:se:firefox:yes:yes')
        self.assertEqual(tomllib.loads((c/'umbriel/config.toml').read_text())['input']['keyboard']['layout'],'se')
        self.assertIn('ocr',(c/'umbriel/bindings/personal.toml').read_text())
        self.assertIn('Alacritty',(c/'noctalia/96-umbra-desktop.toml').read_text())
        a=tomllib.loads((c/'alacritty/alacritty.toml').read_text())
        self.assertEqual(a['general']['import'],['~/.config/alacritty/themes/noctalia.toml'])
        self.assertTrue(a['general']['live_config_reload'])
        self.assertNotIn('colors',a)
        self.assertEqual(a['window']['opacity'],0.8)
        self.assertEqual(a['font']['size'],9)
        self.assertEqual(a['terminal']['shell']['program'],'/usr/bin/fish')
        self.assertEqual(a['terminal']['shell']['args'][1].count('or fastfetch'),1)
        self.assertIn('git_branch',(c/'alacritty/starship.toml').read_text())
        sp.run(['python','-IB','desktop.py','rollback'],cwd=root,check=True,
               env=dict(os.environ,HOME=str(c.parent),XDG_CONFIG_HOME=str(c),XDG_STATE_HOME=str(c.parent/'state')))
        self.assertFalse((c/'alacritty/alacritty.toml').exists())
    def test_preserve_terminal(self):
        for path in ('alacritty.toml','alacritty/alacritty.toml'):
            c=self.trial('personal','recommended:us:none:no:no',path)
            self.assertEqual((c/path).read_text(),'# custom')
            self.assertEqual((c/'alacritty/alacritty.toml').exists(),path.startswith('alacritty/'))
        c=self.trial('standard','personal:us:none:no:no')
        self.assertFalse((c/'alacritty').exists())
    def test_kitty_preserved(self):
        c=self.trial('standard','minimal:us:none:no:no','kitty/kitty.conf')
        self.assertEqual((c/'kitty/kitty.conf').read_text(),'# custom')
    def test_keybinds_panel(self):
        for preset in ('standard', 'personal'):
            c = self.trial(preset, 'recommended:us:none:no:no:no:keys')
            keys = tomllib.loads((c/f'umbriel/bindings/{preset}.toml').read_text())['keybinds']
            self.assertIn('panel-toggle soul/umbriel-keybinds:panel', keys['Mod+Ctrl+K']['action'])
            self.assertFalse(keys['Mod+Ctrl+K']['repeat'])
            self.assertEqual(keys['Mod+Shift+K'], 'cheatsheet-toggle')
            if preset == 'standard':
                self.assertEqual(keys['Mod+K'], 'window-focus-up')

    def test_existing_panel_chord(self):
        import runpy
        add = runpy.run_path(str(root/'guided.py'))['add_keybinds_panel']
        with tempfile.TemporaryDirectory() as tmp:
            main, keys = Path(tmp)/'config.toml', Path(tmp)/'bindings.toml'
            main.write_text('[keybinds]\n"Control+Super+K" = "custom"\n')
            keys.write_text('[keybinds]\n')
            add(keys, main)
            self.assertEqual(keys.read_text(), '[keybinds]\n')

    def test_community(self):
        c=self.trial('personal','personal:se:firefox:yes:yes:auto:cat,notes')
        d=tomllib.loads((c/'noctalia/96-umbra-desktop.toml').read_text())
        self.assertEqual(d['plugins']['enabled'],['dotnetrob/cat','ahmedhossamdev/sticky-notes'])
        self.assertNotIn('umbra_todo',d['widget'])
        self.assertNotIn('Mod+Ctrl+K', (c/'umbriel/bindings/personal.toml').read_text())
    def test_minimal(self):
        c=self.trial('personal','minimal:us:none:no:no')
        self.assertFalse((c/'umbriel/bindings/orbit.toml').exists())
        self.assertFalse((c/'noctalia/96-umbra-desktop.toml').exists())
        terminal=tomllib.loads((c/'alacritty/alacritty.toml').read_text())
        self.assertIn('fastfetch;',terminal['terminal']['shell']['args'][1])
        self.assertNotIn('font',terminal)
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

class FishGreeting(unittest.TestCase):
    def test_terminal_commands(self):
        import shlex
        cmd = tomllib.loads((root/'alacritty/minimal.toml').read_text())['terminal']['shell']['args'][1]
        kitty = shlex.split((root/'kitty/kitty.conf').read_text())
        self.assertEqual(kitty, ['shell','/usr/bin/bash','-c',cmd])
        init = tomllib.loads((root/'alacritty/alacritty.toml').read_text())['terminal']['shell']['args'][1]
        guard = init.strip().splitlines()[-1]
        self.assertIn('functions fish_greeting',guard)
        with tempfile.TemporaryDirectory() as d:
            for name in ('fish','bash','fastfetch'):
                tool=Path(d)/name
                tool.write_text('#!/bin/sh\necho "${0##*/}:$*"\n')
                tool.chmod(0o700)
            for shell, expected in [('fish','fish:-C '+guard),('bash','fastfetch:\nbash:')]:
                result=sp.check_output(['/bin/bash','-c',cmd],text=True,
                    env={'PATH':d,'SHELL':str(Path(d)/shell)})
                self.assertEqual(result.strip(),expected)

class HeliumDesktop(unittest.TestCase):
    def test_both_desktop_ids(self):
        import runpy
        from unittest.mock import patch
        configure=runpy.run_path(str(root/'guided.py'))['configure']
        for name in ('helium','helium-browser'):
            with tempfile.TemporaryDirectory() as d:
                stage=Path(d)
                (stage/'umbriel/bindings').mkdir(parents=True)
                (stage/'noctalia').mkdir()
                for f in ('config.toml','bindings/personal.toml','bindings/orbit.toml'):
                    (stage/'umbriel'/f).write_bytes((root/'umbriel/portable'/f).read_bytes())
                entry=Path('/usr/share/applications')/(name+'.desktop')
                orig=Path.glob
                with patch.object(Path,'glob',lambda p,g,**kwargs: [entry] if p==entry.parent else orig(p,g,**kwargs)):
                    configure(stage,{'umbriel/bindings/orbit.toml':None},'personal',
                              'personal:us:'+name+':no:no:auto:none')
                keys=(stage/'umbriel/bindings/personal.toml').read_text()
                self.assertEqual(keys.count('spawn gio launch '+str(entry)),2)
                dock=tomllib.loads((stage/'noctalia/96-umbra-desktop.toml').read_text())
                self.assertIn(name,dock['dock']['pinned'])
