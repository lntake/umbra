import os,runpy,tempfile,unittest,subprocess as sp,tomllib
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1]
orbit=runpy.run_path(str(R/'orbit/session_orbit.py'))
slots=runpy.run_path(str(R/'session_slots.py'))['slots']
class Tests(unittest.TestCase):
    def test_rows(self):
        g={'a':(-2560,0,2560,1440),'b':(0,0,3440,1440),'c':(0,-1440,3440,1440)}
        p=orbit['row_plan'](g)
        self.assertEqual(p['a'][4:],(6000,1440))
        self.assertEqual(p['b'][0],2560)
        self.assertEqual(p['c'],(0,0,3440,1440,3440,1440))
        raw='uniform vec2 u_resolution;\nvec2 global = (u_origin + gl_FragCoord.xy) / u_canvas;'
        self.assertEqual(orbit['row_shader'](raw,g).count('if (all'),2)
        self.assertEqual(orbit['row_shader'](raw,{'x':g['a']}),raw)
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
    def cycle(self,fail=False,edit=False,animated=False,full=False):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t)
            s=runpy.run_path(str(R/'session.py'))['main'].__globals__
            s.update(H=h,U=h/'original',drop=h/'drop',lock=h/'lock',animated=animated,extras=False,selected=[],inherit=False,check=lambda:None,ctl=lambda *a:'',own=lambda p,b:p.read_bytes()==b,sudo=lambda *a:a[-1].unlink())
            previous=[]
            if full:
                entries=h/'usr/share/wayland-sessions'
                entries.mkdir(parents=True)
                for x in ('umbra','umbra-2','umbra-wide','plasma','umbriel'):
                    f=entries/(x+'.desktop')
                    f.write_text('Name='+x)
                    previous.append((f,f.read_bytes()))
                s['browser_sync']=True
                s['extras']=True
                s['choose_slot'](*slots(h,h))
                self.assertEqual(s['ID'],'umbra-3')
            else:s['choose_slot']('Umbra 2','umbra-2')
            s.update(L=h/'launcher',D=h/'entry')
            u=s['U'];u.mkdir()
            (u/'config.toml').write_text('[include]\nfiles=["outputs.toml","bindings.toml"]\n[general]\nautostart=["noctalia"]\n')
            (u/'outputs.toml').write_text('[output.fake]')
            (u/'bindings.toml').write_text('[keybinds]')
            def register(p,b):
                if fail and p==s['D']:raise OSError('injected')
                p.write_bytes(b)
            s['register']=register
            wave=h/'.local/share/orbit-wallpaper-engine/wave.frag'
            wave.parent.mkdir(parents=True)
            wave.write_text('test')
            if full:
                (u/'bindings.toml').write_text('[keybinds]\n"Mod+Return"="spawn alacritty"')
                with (u/'config.toml').open('a') as f:f.write('[include.optional]\nfiles=["noctalia.toml"]\n[keybinds]\n"Mod+WheelUp"="workspace-previous"\n')
                extras=h/'.config/orbit-wallpaper-engine/shaders'
                extras.mkdir(parents=True)
                for x in ['PS3_Home.frag','other.frag']:(extras/x).write_text('shader')
            original=runpy.run_path
            def load(path,*a,**kw):
                api=original(path,*a,**kw)
                if Path(path).name=='session_orbit.py':api['build']=lambda _:wave
                return api
            with patch.object(runpy,'run_path',load),patch.object(sp,'run'),patch.object(sp,'check_output',return_value=b'[widget.workspaces]\nhide_when_empty=true\n[widget.tray]\ndrawer=true\npeek=false\npinned=[]'):
                if fail:
                    with self.assertRaisesRegex(OSError,'injected'):s['install']()
                else:
                    s['install']()
                    self.assertIn(s['ID']+'-session',s['L'].read_text())
                    self.assertIn('Name=Umbra '+s['ID'][-1],s['D'].read_text())
                    if animated:
                        c=s['P']/'config/umbriel'
                        self.assertIn('session_orbit.py login',(c/'config.toml').read_text())
                        self.assertIn('Mod+Alt+A',tomllib.loads((c/'bindings.toml').read_text())['keybinds'])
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
    def test_third_session(self):self.cycle(animated=True,full=True)
    def test_animated(self):self.cycle(animated=True)
    def test_install(self):self.cycle()
    def test_rollback(self):self.cycle(True)
    def test_preserve(self):self.cycle(edit=True)
if __name__=='__main__':unittest.main()
