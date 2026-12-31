"""Private profile tests. All IPC and native validation are simulated."""
import json, tempfile, tomllib, runpy, subprocess as sp, unittest, shutil
from unittest.mock import patch, Mock
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def api(name,fn):
    return runpy.run_path(str(R/name))[fn].__globals__
class Phase(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.h=Path(tmp.name)
        self.d=self.h/'umbra-3-session'
        self.d.mkdir()
        self.o=api('orbit/session_orbit.py','dispatch')
        self.o['D']=self.d
        self.t=api('session_theme.py','stage')
    def worker_env(self):
        o=self.o
        self.old={'DP-2':(0,0,2560,1440),'DP-3':(2560,0,3440,1440),'HDMI-A-1':(6000,0,3440,1440)}
        self.new={'DP-2':(0,1440,2560,1440),'DP-3':(2560,1440,3440,1440),'HDMI-A-1':(2560,0,3440,1440)}
        o.update(ready=Mock(),check_session=lambda:'15867',restore=Mock(),verify=Mock(),
                 options=lambda:dict(manual=False,shader='wave.frag'),saving=lambda:False,
                 geometry=lambda:self.new,outputs=lambda:list(self.new),layers=lambda:(set(),set(self.new)),
                 F=self.d/'live',D=self.d,P=self.d)
        self.enterContext(patch.object(o['time'],'sleep'))
        return o

    def test_layout_settles(self):
        o=self.worker_env()
        o['geometry']=Mock(side_effect=[self.old,{},self.new,self.new])
        self.assertEqual(o['static_layout']('15867'),self.new)
        self.assertEqual(o['geometry'].call_count,4)
        self.assertRaisesRegex(RuntimeError,'Session changed',o['static_layout'],'other')

    def test_layout_recovery(self):
        o=self.worker_env()
        o['static_layout']=Mock(side_effect=[self.old,self.new])
        o['render']=Mock(side_effect=[o['LayoutChanged']('moved'),None])
        o['worker']()
        self.assertEqual(o['render'].call_args.args,('15867',self.new))
        self.assertEqual(o['render'].call_count,2)

    def test_recovery_guards(self):
        o=self.worker_env()
        o['render']=Mock(side_effect=o['LayoutChanged']('moving'))
        self.assertRaisesRegex(RuntimeError,'Repeated display',o['worker'])
        self.assertEqual(o['render'].call_count,4)
        o['render'].reset_mock()
        o['saving']=lambda:True
        o['worker']()
        o['saving']=lambda:False
        o['options']=lambda:dict(manual=True)
        o['worker']()
        o['render'].assert_not_called()

    def test_renderer_exit_cleanup(self):
        o=self.worker_env()
        o.update(settings=lambda t:{'ORBIT_WALLPAPER_SCALE_BETWEEN_MONITORS':'0'},
                 cmd=lambda *args:'true',palette=lambda *args:True,
                 layers=lambda:(set(self.old),set()))
        for layout,err in [(self.new,o['LayoutChanged']),(self.old,RuntimeError)]:
            o['geometry']=Mock(side_effect=[self.old,layout])
            child=Mock()
            child.poll.side_effect=[None,None,None,2,2,2]
            with patch.object(sp,'run'),patch.object(sp,'Popen',return_value=child):
                with self.assertRaises(err) as caught:o['render']('15867',self.old)
                self.assertIs(type(caught.exception),err)
            self.assertFalse(o['F'].exists())

    def test_power_event_waits_and_rechecks_session(self):
        o=self.worker_env()
        o.update(check_session=Mock(return_value='15867'),dispatch=Mock())
        with patch.object(o['sys'],'argv',['worker','power']),patch.object(o['os'],'umask'),patch.object(o['fcntl'],'flock') as lock:
            o['main']()
            self.assertEqual(lock.call_args.args[1],o['fcntl'].LOCK_EX)
            o['dispatch'].assert_called_once_with('power')
            o['dispatch'].reset_mock()
            o['check_session'].side_effect=['15867','15867',RuntimeError('Session changed')]
            self.assertRaisesRegex(RuntimeError,'Session changed',o['main'])
            o['dispatch'].assert_not_called()

    def test_toggle_after_fallback(self):
        o=self.worker_env()
        o.update(options=lambda:dict(manual=False,shader='wave.frag',fps=30),choices=lambda:['wave.frag'],
                 start=Mock(),write=Mock(),owned=lambda:False)
        with patch.object(shutil,'which',return_value=None):o['dispatch']('toggle')
        o['start'].assert_called_once()
        o['write'].assert_not_called()

    def test_existing_and_custom_scroll(self):
        a,b=self.t['wheel']('[keybinds]\n"Mod+Ctrl+WheelUp"="zoom-in"\n"Mod+Shift+WheelDown"="custom"', '[keybinds]\n"Mod+WheelUp"="workspace-previous"')
        self.assertIn(b'window-focus-left',b)
        self.assertIn(b'custom',a)
        self.assertIn(b'zoom-in',a)
        self.assertIn(b'Mod+Alt+WheelDown',a)
    def test_rotation(self):
        names=['a','b','c']
        with patch.object(shutil,'which',return_value=None):
            self.o['favorite']('a',names)
            self.assertEqual(self.o['rotation'](names),['b','c'])
            self.assertEqual(self.o['select']({'shader':'a'},'prev',['b','c'])['shader'],'c')
            with self.assertRaises(RuntimeError):self.o['favorite']('b',names)
            self.o['favorite']('a',names)
            self.assertEqual(self.o['rotation'](names),['b','c','a'])
    def test_select(self):
        with self.assertRaises(RuntimeError):self.o['select']({},'use:../bad.frag',['wave.frag'])
        self.assertEqual(self.o['select']({},'use:PS3_Home.frag',['PS3_Home.frag'])['shader'],'PS3_Home.frag')
    def test_upstream(self):
        o=self.o
        binpath=self.h/'.local/bin'
        binpath.mkdir(parents=True)
        for t in ('settings','control','helper'):
            (binpath/('orbit-wallpaper-'+t)).write_text(' '.join('ORBIT_WALLPAPER_'+k for k in ('SERVICE','CONFIG_DIR','CONTROL_FILE','STATUS_FILE','EVENTS_FILE','CONTROL_STATE_FILE')))
        data=self.h/'.local/share/orbit-wallpaper-engine'
        (data/'settings').mkdir(parents=True)
        for name in ('settings/WallpaperSettings.qml','settings/StandaloneSettings.qml','wave.frag','shader-blacklist.json'):(data/name).touch()
        (self.d/'shaders').mkdir()
        (self.d/'shaders/wave.frag').touch()
        (self.d/'seed').touch()
        self.assertTrue(o['prepare_native'](self.d,self.h))
        env=o['gui_env']()
        self.assertEqual(env['ORBIT_WALLPAPER_SERVICE'],o['UNIT'])
        self.assertTrue(env['HOME'].startswith(str(self.d)))
        cfg=Path(env['ORBIT_WALLPAPER_CONFIG_FILE'])
        (cfg.parent/'shaders/blue.frag').touch()
        cfg.write_text('ORBIT_WALLPAPER_SHADER=blue.frag\nORBIT_WALLPAPER_TARGET_FPS=48\nORBIT_WALLPAPER_SPEED=0.6\n')
        self.assertEqual(o['options']()['shader'],'blue.frag')
        self.assertEqual(o['options']()['fps'],48)
        o['write'](dict(manual=False,shader='wave.frag',fps=60))
        self.assertEqual(o['native_config']()['SPEED'],'0.6')
        self.assertEqual(o['options']()['shader'],'wave.frag')
    def test_upgrade_shortcut(self):
        u=api('session_update.py','update')
        w=self.d/'worker'
        for raw in ('[keybinds]','[keybinds]\n"Mod+Ctrl+W"={ action="spawn /usr/bin/python -IB '+str(w)+' menu # Orbit menu",repeat=false}'):
            self.assertIn(b'settings # Orbit settings',u['shortcut'](raw,w))
        with self.assertRaises(RuntimeError):u['shortcut']('[keybinds]\n"Mod+Ctrl+W"="custom"',w)
    def test_widget(self):
        g=api('session_appearance.py','shell')
        root=self.h/'plugin';root.mkdir()
        (root/'main.py').write_text('from __future__ import annotations\nimport os\nprint(os.environ["XDG_DATA_HOME"],"gui-config-path")')
        g['isolate_settings'](root,self.d)
        self.assertIn(str(self.d/'settings-data'),sp.check_output(['python','-IB',root/'main.py'],text=True))
        self.assertEqual((self.d/'settings-data/umbriel-settings/gui-config-path').read_text().strip(),str(self.d/'config/umbriel/config.toml'))
    def test_update(self):self.update_case(False)
    def test_update_rollback(self):self.update_case(True)
    def update_case(self,fail):
        import hashlib
        u=api('session_update.py','update')
        u['H']=self.h
        d=self.d
        n=d/'config/noctalia';c=d/'config/umbriel';w=d/'orbit/session_orbit.py';browser=d/'browser-accent/sync.py'
        for f in (n,c,w.parent,browser.parent):f.mkdir(parents=True)
        b=c/'bindings.toml'
        b.write_text('[keybinds]\n"Mod+Ctrl+W"={ action="spawn /usr/bin/python -IB '+str(w)+' menu # Orbit menu",repeat=false}')
        w.write_text('old')
        browser.write_text('existing hook')
        m=d/'manifest.json'
        m.write_text(json.dumps({'slot':'umbra-3','files':{str(f.relative_to(d)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [b,w,browser]}}))
        initial=[f.read_bytes() for f in (b,w,browser,m)]
        a=api('session_appearance.py','shell')
        def export(env):
            cfg={'bar':{'default':{'end':['tray','control-center']}}}
            for f in n.glob('*.toml'):cfg.update(tomllib.loads(f.read_text()))
            return cfg
        original=runpy.run_path
        def load(f):
            data=original(f)
            data.update(export=export,available=lambda:True,prepare_native=lambda path,home: (path/'native').mkdir() or (path/'native/config').write_text('test'))
            return data
        with patch.object(runpy,'run_path',load),patch.object(sp,'run',side_effect=RuntimeError('validation') if fail else None):
            if fail:
                with self.assertRaisesRegex(RuntimeError,'validation'):u['update'](d,False)
                self.assertEqual([f.read_bytes() for f in (b,w,browser,m)],initial)
                self.assertFalse((d/'orbit/native').exists())
                self.assertFalse(list(n.glob('*.toml')))
            else:
                u['update'](d,False)
                self.assertIn(' settings # Orbit settings',b.read_text())
                self.assertEqual(json.loads(m.read_text())['files']['config/umbriel/bindings.toml'],
                                 hashlib.sha256(b.read_bytes()).hexdigest())
                self.assertIn('orbit/native/config',json.loads(m.read_text())['files'])
                self.assertIn('helium-browser',browser.read_text())
                self.assertTrue(export({})['widget']['tray']['drawer'])
                self.assertTrue(export({})["widget"]["tray"]["detached_panel"])
                self.assertEqual(export({})["widget"]["tray"]["drawer_background_opacity"], 0.75)
    def test_browser(self):
        g=api('session_browser.py','sync')
        log=['d0bcff']
        g.update(R=self.d,B=self.d/'backup',O=self.d/'color',guard=lambda:None,current=lambda:log[-1],change=log.append)
        for external in (False,True):
            for colour in ('3399ff','ff3388'):
                g['O'].write_text('#'+colour)
                g['sync']()
                self.assertEqual(log[-1],colour)
            if external:log.append('111111')
            g['sync'](True)
            self.assertEqual(log[-1],'111111' if external else 'd0bcff')
            self.assertFalse(g['B'].exists())
    def profile(self,app):
        d=self.d
        u=d/'config/umbriel';n=d/'config/noctalia'
        for f in (u,n):f.mkdir(parents=True)
        (u/'config.toml').write_text('[include.optional]\nfiles=["noctalia.toml"]\n[keybinds]\n"Mod+WheelDown"="workspace-next"')
        (u/'bindings.toml').write_text('[keybinds]\n"Mod+Return"={action="spawn '+app+'",repeat=false}')
        (u/'noctalia.toml').write_text('[colors.border]\nfocused="#d0bcffff"\nunfocused="#aaaaaa"')
        with patch.object(sp,'run'):self.t['stage'](d,R,self.h,True)
        a=tomllib.loads((n/'zzz-umbra-theme.toml').read_text())
        self.assertFalse(a['dock']['reserve_space'])
        self.assertIn('window-focus-right',(u/'config.toml').read_text())
        self.assertIn('Mod+Shift+WheelUp',(u/'bindings.toml').read_text())
        self.assertIn(str(d/'terminal-theme/palette.toml'),(u/'bindings.toml').read_text())
        self.assertIn('{{ colors.primary.default.hex }}ff',(d/'border.in').read_text())
        self.assertIn(str(d),(n/'zzz-umbra-browser.toml').read_text())
        self.assertEqual(runpy.run_path(str(d/'browser-accent/sync.py'))['UNIT'],'umbra-3-session-browser-accent.service')
    def test_kitty(self):self.profile('kitty')
    def test_alacritty(self):self.profile('alacritty')
    def test_palette(self):
        try:from PIL import Image
        except ImportError:self.skipTest('Pillow missing')
        o=self.o
        folder=self.d/'.cache'/o['NAME'];folder.mkdir(parents=True)
        live=self.d/'live';live.touch()
        o.update(F=live,check_session=lambda:1,layers=lambda:({'DP-2'},set()),cmd=lambda *a:str(self.d/'theme-blue.frag.png'),options=lambda:{'shader':'blue.frag'})
        for color in ('black','blue'):
            Image.new('RGB',(32,32),color).save(folder/'DP-2.png')
            self.assertEqual(o['palette'](self.d,['DP-2']),color=='blue')
    def test_plugins(self):
        g=runpy.run_path(str(R/'guided.py'))
        b=tomllib.loads(g['bar'](['send','keys','todo','notes','cat']))
        self.assertEqual(b['plugin_settings'][g['PLUGINS']['send']],dict(visibility='hidden',auto_accept='off'))
        self.assertIn('umbra_send',b['bar']['default']['start'])
    def test_private_stage_with_plugins(self):
        g=runpy.run_path(str(R/'guided.py'))
        s=api('session_appearance.py','shell')
        s['H']=self.h
        u=self.d/'config/umbriel';n=self.d/'config/noctalia'
        for f in (u,n):f.mkdir(parents=True)
        (u/'config.toml').touch()
        plugin=self.h/'.local/state/noctalia/plugins/materialized/community/localsend-plus'
        plugin.mkdir(parents=True)
        (plugin/'plugin.toml').write_text('id="0rgl/localsend-plus"\nversion="1.6.1"\n[[widget]]\nid="widget"')
        keys=plugin.parent/'umbriel-keybinds'
        keys.mkdir()
        (keys/'plugin.toml').write_text('id="soul/umbriel-keybinds"\nversion="2.0.0"\n[[widget]]\nid="bar"\n[[panel]]\nsetting=[{key="config_path"},{key="scan_includes"}]')
        (plugin/'controller').mkdir()
        s['export']=lambda env:dict(plugins=dict(enabled=['0rgl/localsend-plus','soul/umbriel-keybinds']),widget=dict(workspaces=dict(hide_when_empty=True),tray=dict(drawer=True,detached_panel=True,drawer_background_opacity=0.75,peek=False,pinned=[])))
        with patch.object(sp,'run',return_value=sp.CompletedProcess([],0,'','')),patch.object(runpy,'run_path',return_value=dict(digest=lambda p:'ok',controller_hash='ok')),patch.object(shutil,'which',return_value='/bin/sh'):
            s['shell'](n,u,self.d,g,['send','keys'],False,False)
        self.assertEqual(tomllib.loads((n/'config.toml').read_text())['plugins']['enabled'],['0rgl/localsend-plus','soul/umbriel-keybinds'])
        prefs=tomllib.loads((n/'config.toml').read_text())['plugin_settings']['soul/umbriel-keybinds']
        self.assertEqual(prefs,dict(scan_includes=True,config_path=str(u/'config.toml')))
        self.assertTrue((self.d/'data/noctalia/plugins/localsend-plus/plugin.toml').exists())
if __name__=='__main__':unittest.main()
