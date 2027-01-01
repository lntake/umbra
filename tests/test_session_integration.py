import os,runpy,tempfile,unittest,subprocess as sp,tomllib
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1]
orbit=runpy.run_path(str(R/'orbit/session_orbit.py'))
slots=runpy.run_path(str(R/'session_slots.py'))['slots']
class Tests(unittest.TestCase):
    def test_no_wave_offers_private_build(self):
        fn=runpy.run_path(str(R/'session.py'))['choose_orbit']
        with tempfile.TemporaryDirectory() as h,patch('builtins.input',side_effect=['n','y']):
            fn.__globals__['H']=Path(h)
            calls=[]
            fn.__globals__['dependencies']=lambda:calls.append(True)
            self.assertFalse(fn())
            self.assertTrue(fn())
            self.assertEqual(calls,[True])

    def test_media_without_visualizer(self):
        media=runpy.run_path(str(R/'session_appearance.py'))['media']
        guided=runpy.run_path(str(R/'guided.py'))
        current=tomllib.loads(guided['bar']([]))
        host={'bar':{'default':{'start':[],'center':[],'end':['media','tray']}},
              'widget':{'media':{'hide_artist':True}}}
        changes=media(host,current)
        self.assertTrue(changes['widget.media.hide_artist'])
        self.assertEqual(changes['bar.default.end'][:2],['media','tray'])
        self.assertNotIn('audio_visualizer',changes['bar.default.end'])

    def test_explicit_media_visibility(self):
        media=runpy.run_path(str(R/'session_appearance.py'))['media']
        current=tomllib.loads(runpy.run_path(str(R/'guided.py'))['bar']([]))
        host={'bar':{'default':{'start':[],'center':[],'end':['media','tray']}},
              'widget':{'media':{'hide_when_idle':False}}}
        self.assertIs(media(host,current)['widget.media.hide_when_idle'],False)

    def test_rows(self):
        g={'a':(-2560,0,2560,1440),'b':(0,0,3440,1440),'c':(0,-1440,3440,1440)}
        p=orbit['row_plan'](g)
        self.assertEqual(p['a'][4:],(6000,1440))
        self.assertEqual(p['b'][0],2560)
        self.assertEqual(p['c'],(0,0,3440,1440,3440,1440))
        for shader in orbit['ROW_SHADERS']:
            env = orbit['layout_env'](g, shader)
            self.assertEqual(env['UMBRA_GEOMETRY_c'], '0,0,1440,0,-1440,3440,1440')
        env = orbit['layout_env'](g, 'other.frag')
        self.assertTrue(all(v.endswith(',6000,2880') for v in env.values()))
    def test_power(self):
        select=orbit['select']
        d=dict(shader='a',manual=False,fps=30)
        for op in ('off','power','login','fps','next'):d=select(d,op,['a','b'])
        self.assertEqual(d,dict(shader='b',manual=True,fps=60))
    def test_collision(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t)
            self.assertEqual(slots(h,h)[0],'Umbra')
            d=h/'usr/share/wayland-sessions';d.mkdir(parents=True)
            (d/'other.desktop').write_text('Name=Umbra\n')
            (d/'umbra-wide.desktop').write_text('Name=Umbra Wide')
            self.assertEqual(slots(h,h)[1],'umbra-2')
            (d/'umbra-2.desktop').symlink_to('absent')
            self.assertEqual(slots(h,h)[1],'umbra-3')
    def cycle(self,fail=False,edit=False,animated=False,full=False,extra=None,preset="standard",layout="us",browser=False,greeter=False,power=True,shaders=0):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t)
            s=runpy.run_path(str(R/'session.py'))['main'].__globals__
            s.update(keyboard_layout=layout,browser_sync=browser,greeter_sync=greeter,preset=preset,H=h,U=h/'original',drop=h/'drop',lock=h/'lock',animated=animated,extras=bool(shaders),selected=[],inherit=extra is not False,check=lambda:None,ctl=lambda *a:'',own=lambda p,b:p.read_bytes()==b,sudo=lambda *a:a[-1].unlink())
            previous=[]
            if full:
                entries=h/'usr/share/wayland-sessions'
                entries.mkdir(parents=True)
                for x in ('umbra','umbra-2','umbra-wide','plasma','umbriel'):
                    f=entries/(x+'.desktop')
                    f.write_text('Name='+x)
                    previous.append((f,f.read_bytes()))
                s['browser_sync']=True
                s['greeter_sync']=True
                s['extras']=True
                s['choose_slot'](*slots(h,h))
                self.assertEqual(s['ID'],'umbra-3')
            else:s['choose_slot']('Umbra 2','umbra-2')
            s.update(L=h/'launcher',D=h/'entry')
            u=s['U'];u.mkdir()
            (u/'config.toml').write_text('[include]\nfiles=["outputs.toml","bindings.toml"]\n[general]\nautostart=["noctalia"]\n')
            with (u/'config.toml').open('a') as f:
                f.write('[input.cursor] # existing theme\nsize = 24\n[input.focus]\n')
            (u/'outputs.toml').write_text('[output.fake]')
            (u/'bindings.toml').write_text('[keybinds]')
            if extra is not None:
                with (u/'config.toml').open('a') as f:
                    f.write('[include.optional]\nfiles=["extra.toml"]\n')
                (u/'extra.toml').write_text('[general]\nautostart=["private-command"]')
                previous.extend((f,f.read_bytes()) for f in u.iterdir())
            def register(p,b,published):
                if fail and p==s['D']:raise OSError('injected')
                p.write_bytes(b)
                published[p] = p.stat()
            s['register']=register
            def build(root):
                (root/'wave.frag').write_text('upstream')
                binary=root/'renderer'
                binary.write_text('fixture')
                return binary
            if shaders:
                folder=h/'.config/orbit-wallpaper-engine/shaders'
                folder.mkdir(parents=True)
                for i in range(shaders):(folder/f'{i}.frag').write_text('extra')
            if full:
                (u/'bindings.toml').write_text('[keybinds]\n"Mod+Return"="spawn alacritty"')
                with (u/'config.toml').open('a') as f:f.write('[include.optional]\nfiles=["noctalia.toml"]\n[keybinds]\n"Mod+WheelUp"="workspace-previous"\n')
                extras=h/'.config/orbit-wallpaper-engine/shaders'
                extras.mkdir(parents=True)
                for x in ['PS3_Home.frag','other.frag']:(extras/x).write_text('shader')
            original=runpy.run_path
            def load(path,*a,**kw):
                api=original(path,*a,**kw)
                if Path(path).name=='session_orbit.py':api['build']=build
                return api
            with patch('shutil.which',side_effect=lambda name:None if name=='powerprofilesctl' and not power else '/fake'),patch.object(runpy,'run_path',load),patch.object(sp,'run'),patch.object(sp,'check_output',return_value=b'[widget.workspaces]\nhide_when_empty=true\n[widget.tray]\ndrawer=true\ndetached_panel=true\ndrawer_background_opacity=0.75\npeek=false\npinned=[]'):
                if extra is True:
                    with self.assertRaisesRegex(RuntimeError,'Extra Umbriel includes.*decline settings import'):
                        s['install']()
                elif fail:
                    with self.assertRaisesRegex(OSError,'injected'):s['install']()
                else:
                    s['install']()
                    self.assertIn(s['ID']+'-session',s['L'].read_text())
                    self.assertIn('Name=Umbra '+s['ID'][-1],s['D'].read_text())
                    shell=tomllib.loads((s['P']/'config/noctalia/config.toml').read_text())
                    self.assertIs(shell['notification']['follow_focused_output'],True)
                    self.assertEqual(shell['osd'],dict(follow_focused_output=True,kinds=dict(media=False,media_volume=False)))
                    self.assertEqual(shell['lockscreen']['transition'],['fade'])
                    self.assertEqual(shell['lockscreen']['transition_duration'],300)
                    self.assertIs(shell['widget']['audio_visualizer']['show_when_idle'],True)
                    self.assertEqual(shell.get('shell',{}).get('greeter_sync'),{'auto_sync':True} if full or greeter else None)
                    if extra is False:
                        self.assertEqual(shell['shell']['launcher'],dict(layout='simple',categories=False,compact=True,app_grid=False))
                        cu=s['P']/'config/umbriel'
                        keys=cu/f'bindings/{preset}.toml'
                        self.assertTrue(keys.is_file())
                        if preset=='personal':
                            data=tomllib.loads(keys.read_text())['keybinds']
                            self.assertIn('workspace-set-layout',data['Mod+L'])
                            self.assertIn('alacritty',data['Mod+Return'])
                            self.assertIn(str(cu/'personal.py'),keys.read_text())
                            self.assertTrue((cu/'personal.py').is_file())
                        self.assertFalse((cu/'extra.toml').exists())
                        self.assertNotIn('extra.toml',(cu/'config.toml').read_text())
                    config=tomllib.loads((s['P']/'config/umbriel/config.toml').read_text())
                    if extra is False:
                        self.assertEqual(config['layout']['mode'],'dwindle')
                    else:
                        self.assertNotIn('layout',config)
                        self.assertEqual(config['input']['cursor'],{'size':24,'follows_focus':True})
                        self.assertEqual(config['input']['focus']['follows_mouse'],'sloppy')
                    self.assertTrue(Path(shell['wallpaper']['default']['path']).read_bytes().startswith(b'\x89PNG'))
                    self.assertEqual('power_profile_changed' in shell.get('hooks',{}),animated and power)
                    self.assertEqual((s['P']/'orbit').exists(),animated)
                    self.assertEqual('browser-accent/sync.py login' in str(config),browser or full)
                    if extra is False:self.assertEqual(config['input']['keyboard']['layout'],layout)
                    if animated:
                        self.assertEqual((s['P']/'orbit/shaders/wave.frag').read_text(),'upstream')
                        self.assertEqual(len(list((s['P']/'orbit/shaders').glob('*.frag'))),3 if full else shaders+1)
                    if animated:
                        c=s['P']/'config/umbriel'
                        self.assertIn('session_orbit.py login',(c/'config.toml').read_text())
                        self.assertIn('Mod+Alt+A',tomllib.loads((keys if extra is False else c/'bindings.toml').read_text())['keybinds'])
                    if full:
                        self.assertIn('browser-accent/sync.py login',(c/'config.toml').read_text())
                        self.assertIn('Mod+Ctrl+Alt+W',(c/'bindings.toml').read_text())
                        self.assertIn('terminal-theme/palette.toml',(c/'bindings.toml').read_text())
                        self.assertNotIn('umbra-2-session',(c/'config.toml').read_text())
                    if edit:(s['P']/'edit').touch()
                    s['uninstall']()
            self.assertFalse(any(s[k].exists() for k in ('P','L','D')))
            self.assertEqual(bool(list(h.rglob('umbra-saved-*'))),edit)
            for f,raw in previous:self.assertEqual(f.read_bytes(),raw)
            if not full:self.assertEqual((u/'bindings.toml').read_text(),'[keybinds]')
    def test_personal_clean_orbit(self):
        self.cycle(extra=False,preset='personal',animated=True)
    def test_settings_independent(self):
        choose=runpy.run_path(str(R/'session.py'))['choose_plugins']
        for answers,want in [(['','','n'],['settings','keys']),(['n','','n'],['keys']),(['','n','n'],['settings']),(['n','n','n'],[]),(['n','n','y']+['n']*5,[])]:
            with patch('builtins.input',side_effect=answers):
                self.assertEqual(choose(),want)
    def test_one_settings_choice(self):
        choose=runpy.run_path(str(R/'session.py'))['choose_settings']
        with tempfile.TemporaryDirectory() as t:
            u=Path(t)/'umbriel'
            choose.__globals__['U']=u
            with patch('builtins.input',side_effect=AssertionError):
                self.assertFalse(choose())
            (u.parent/'noctalia').mkdir()
            for answer,expected in [('',False),('n',False),('yes',True)]:
                with patch('builtins.input',return_value=answer) as prompt:
                    self.assertEqual(choose(),expected)
                    prompt.assert_called_once()
                    self.assertIn('Umbriel and Noctalia',prompt.call_args.args[0])
                u.mkdir(exist_ok=True)
                (u/'config.toml').touch()
    def test_clean_skips_extra_include(self):self.cycle(extra=False)
    def test_import_rejects_extra_include(self):self.cycle(extra=True)
    def test_third_session(self):self.cycle(animated=True,full=True)
    def test_animated(self):self.cycle(animated=True)
    def test_install(self):self.cycle()
    def test_rollback(self):self.cycle(True)
    def test_preserve(self):self.cycle(edit=True)
if __name__=='__main__':unittest.main()


class OptionMatrix(unittest.TestCase):
    def test_alongside(self):
        from itertools import product
        profiles=[(False,p,l) for p in ('standard','personal') for l in ('us','se')]+[(None,'standard','us')]
        orbit_modes=[(False,False,0)]+[(True,p,n) for p,n in product((False,True),range(3))]
        for (extra,preset,layout),browser,greeter,(animated,power,shaders) in product(profiles,(False,True),(False,True),orbit_modes):
            with self.subTest(case=(extra,preset,layout,browser,greeter,animated,power,shaders)):
                Tests.cycle(self,extra=extra,preset=preset,layout=layout,browser=browser,greeter=greeter,animated=animated,power=power,shaders=shaders)
