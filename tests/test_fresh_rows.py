"""Fresh row renderer dispatch and first-login greeter checks. No live services."""
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch, Mock
import os

orbit = Path(__file__).resolve().parents[1]/'orbit'
rows = runpy.run_path(str(orbit/'fresh_rows.py'))
wave = 'uniform vec2 u_resolution;\nvec2 global = (u_origin + gl_FragCoord.xy) / u_canvas;'


class Rows(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        path = self.root/rows['name']
        (path/'shaders').mkdir(parents=True)
        self.shader = path/'shaders/wave.frag'
        self.shader.write_text(wave)
        (path/'wave.frag').write_text(wave)
        self.env = dict(ORBIT_WALLPAPER_SHADER='wave.frag',ORBIT_WALLPAPER_SCALE_BETWEEN_MONITORS='1')
        self.g = {'A':(0,1440,2560,1440),'B':(2560,1440,3440,1440),'C':(2560,0,3440,1440)}
        self.api = rows['shared']()
        self.api.update(outputs=lambda:list(self.g),geometry=lambda:self.g)

    def plan(self):
        return rows['plan'](self.api,self.env,self.root,self.root)

    def test_rows(self):
        env = self.plan()
        self.assertEqual(env['UMBRA_GEOMETRY_A'],'0,2880,1440,0,1440,6000,1440')
        self.assertEqual(env['UMBRA_GEOMETRY_B'],'0,2880,1440,2560,1440,6000,1440')
        self.assertEqual(env['UMBRA_GEOMETRY_C'],'2560,1440,1440,2560,0,3440,1440')
        self.env['ORBIT_WALLPAPER_SHADER']='PS3_Home.frag'
        self.assertEqual(self.plan(), env)
        self.g['C']=(6000,1440,3440,1440)
        self.assertTrue(all(v.endswith(',9440,1440') for v in self.plan().values()))
        self.assertEqual(self.shader.read_text(),wave)

    def test_stock(self):
        for k in self.env:
            with patch.dict(self.env,{k:'0'}):
                self.assertIsNone(self.plan())
        with patch.dict(self.g,{'A':self.g['A']},clear=True):
            self.assertIsNone(self.plan())
        self.shader.write_text('custom')
        self.assertIsNone(self.plan())

    def test_build(self):
        src=self.root/'src'
        src.mkdir()
        (src/'renderer.c').write_text('input')
        dest=self.root/'out'
        (src/'wave.frag').write_text(wave)
        import subprocess
        def git(*args):
            return subprocess.check_output(['git', '-C', src, *args], text=True).strip()
        git('init', '-q')
        git('add', '.')
        git('-c', 'user.name=Test', '-c', 'user.email=test@localhost', 'commit', '-qm', 'fixture')
        api = rows['shared']()
        build = api['build']
        api['REV'] = git('rev-parse', 'HEAD')
        (src/'renderer.c').write_text('local edit')
        real_run = subprocess.run
        def make(args, **kwargs):
            if args[0] != 'make':
                return real_run(args, **kwargs)
            cwd = kwargs['cwd']
            self.assertEqual((cwd/'renderer.c').read_text(),'input corrected')
            (cwd/rows['name']).write_text('bin')
        with patch.dict(rows['build'].__globals__,shared=lambda:api), patch.dict(
                build.__globals__, REV=api['REV'], patch=lambda s:s+' corrected'), patch('subprocess.run',side_effect=make):
            rows['build'](src,dest)
            self.assertRaises(FileExistsError,rows['build'],src,dest)
            api['REV'] = 'wrong'
            self.assertRaises(RuntimeError,rows['build'],src,dest)
        self.assertEqual(dest.read_text(),'bin')
        self.assertEqual((src/'renderer.c').read_text(),'local edit')


class MultiGreeter(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        with patch.dict(os.environ, HOME=tmp.name, XDG_STATE_HOME=tmp.name):
            self.request=runpy.run_path(str(orbit/'portal.py'))['request_greeter']
        self.g=self.request.__globals__
        self.ticket=self.g['state']/'greeter-request'
        self.ticket.write_text('auto')
        self.photos={'A':'a.png','B':'b.png','C':'c.png'}
        self.targets=self.photos.copy()
        def ipc(*args):
            if args[2]=='wallpaper-get':return self.photos[args[3]]
            if args[2]=='config-get':return 'true'
            return 'ok'
        self.ipc=Mock(side_effect=ipc)
        self.g.update(session=lambda:True, portable_outputs=lambda:sorted(self.photos),
            native_surface=lambda:True,global_wallpaper=lambda:True,mapped=lambda *a:True,
            portable_ready=lambda:True,renderer_id=lambda:'id',time=Mock(),run=self.ipc,
            wallpaper=Mock(side_effect=AssertionError('Global wallpaper must stay independent')))

    def sync(self):
        self.request(targets=self.targets,invocation='id')

    def test_auto(self):
        self.sync()
        self.assertFalse(self.ticket.exists())
        self.ipc.assert_any_call('noctalia','msg','greeter-sync')
        self.ipc.assert_any_call('noctalia','msg','config-set','shell.greeter_sync.auto_sync','true')

    def test_once(self):
        self.ticket.write_text('once')
        self.sync()
        self.assertFalse(self.ticket.exists())
        self.assertFalse(any('config-set' in call.args for call in self.ipc.call_args_list))

    def test_preserve_request_on_change(self):
        for change in (lambda:self.photos.pop('C'),lambda:self.photos.update(B='other'),
                       lambda:self.g.update(renderer_id=lambda:'changed')):
            self.photos=self.targets.copy()
            self.g['time'].sleep.side_effect=lambda delay:change()
            self.sync()
            self.assertTrue(self.ticket.exists())
        self.assertFalse(any('greeter-sync' in call.args for call in self.ipc.call_args_list))

    def test_unmapped(self):
        self.g['mapped']=lambda n,_:n!='B'
        self.sync()
        self.assertTrue(self.ticket.exists())
