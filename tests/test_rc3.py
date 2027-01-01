"""Simulate interruption at the point where a file becomes visible."""
import json
from pathlib import Path
import tempfile, os, runpy, unittest, subprocess as sp
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class Recovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        self.home = h = Path(tmp.name)
        self.g = runpy.run_path(str(ROOT/'desktop.py'))['install'].__globals__
        self.g.update(cfg=h/'cfg',state=h/'state',run=lambda *args:'fixture')
        self.name = self.g['main_file']
        self.dest = h/'cfg'/self.name
        self.latest = h/'state/latest'
        for path, value in [(self.dest,'old'), (h/'stage'/self.name,'new')]:
            path.parent.mkdir(parents=True)
            path.write_text(value)

    def deploy(self):
        self.g['install'](self.home/'stage',[self.name],True)

    def test_edit_after_backup(self):
        def run(*args):
            if args[0]=='git':
                self.dest.write_text('external')
            return 'fixture'
        self.g['run']=run
        with self.assertRaisesRegex(SystemExit,'Concurrent'):
            self.deploy()
        self.assertEqual(self.dest.read_text(),'external')
        self.assertTrue(self.latest.exists())

    def test_interruption_after_replace(self):
        copy=self.g['copy']
        def interrupt(src,dst,**kw):
            copy(src,dst,**kw)
            if src==self.home/'stage'/self.name:
                raise KeyboardInterrupt
        self.g['copy']=interrupt
        with self.assertRaises(KeyboardInterrupt):
            self.deploy()
        self.assertEqual(self.dest.read_text(),'old')
        self.assertFalse(self.latest.exists())

    def test_interruption_after_link(self):
        self.dest.unlink()
        link=os.link
        def interrupt(*args):
            link(*args)
            raise KeyboardInterrupt
        with patch('os.link',side_effect=interrupt), self.assertRaises(KeyboardInterrupt):
            self.deploy()
        self.assertFalse(self.dest.exists())
        self.assertFalse(self.latest.exists())

    def test_missing_metadata(self):
        self.deploy()
        backup=self.latest.parent/self.latest.read_text()
        for name in ('originals.json','deployed.json','manifest.json'):
            path=backup/name
            original=path.read_bytes()
            path.unlink()
            with self.assertRaises(SystemExit):
                self.g['rollback']()
            self.assertEqual(self.dest.read_text(),'new')
            path.write_bytes(original)

    def test_registration(self):
        h=self.home
        g=runpy.run_path(str(ROOT/'session.py'))['install'].__globals__
        def build(folder):
            dest=folder/'config'/self.name
            dest.parent.mkdir(parents=True)
            dest.touch()
        def sudo(cmd,*args):
            dest=Path(args[-1])
            self.assertEqual(dest.parent,h)
            if cmd.endswith('/install'):
                dest.write_bytes(Path(args[-2]).read_bytes())
            elif cmd.endswith('/ln'):
                os.link(args[-2],dest)
                if dest==g['D']:
                    raise OSError('injected')
            elif cmd.endswith('/rm'):
                dest.unlink()
            else:
                self.fail(cmd)
        g.update(P=h/'profile',L=h/'launcher',D=h/'entry',ID='umbra',build=build,
                 check=lambda:None,sudo=sudo,own=lambda p,b:p.read_bytes()==b)
        with patch.object(sp,'check_output',return_value=str(h/'.umbra-fixture')), self.assertRaisesRegex(OSError,'injected'):
            g['install']()
        self.assertFalse(any(g[k].exists() for k in ('P','L','D')))

    def test_bad_plugin(self):
        api=runpy.run_path(str(ROOT/'session_appearance.py'))
        root=self.home/'plugin'
        root.mkdir()
        (root/'plugin.toml').touch()
        (root/'link').symlink_to('plugin.toml')
        self.assertFalse(api['compatible_plugin'](root,'test','item'))
        api['copy_plugin'](root,self.home/'target')
        self.assertFalse((self.home/'target').exists())

    def test_unknown_runtime(self):
        doctor=runpy.run_path(str(ROOT/'doctor.py'))['diagnose']
        (self.home/'cfg/noctalia').mkdir()
        with patch.dict(os.environ,XDG_CONFIG_HOME=str(self.home/'cfg')):
            self.assertEqual(doctor(self.home,None,lambda *a:'' if 'validate' in a else None),3)

    def test_browser_apply_and_restore(self):
        with patch.dict(os.environ, HOME=str(self.home)):
            helium = runpy.run_path(str(ROOT/'orbit/portal.py'))['helium']
            browser = runpy.run_path(str(ROOT/'session_browser.py'))
        policy = self.home/'policy.json'
        color = self.home/'accent'
        color.write_text('#AABBCC')
        def write(value):
            policy.write_text(json.dumps({'BrowserThemeColor':value}))
        write('123456')
        browser['current'].__globals__['J'] = policy
        def run(*args):
            if args[0] == browser['writer']:
                write(args[1])
        with patch.dict(helium.__globals__, color=color, run=run, session=lambda:True), patch.object(
                runpy,'run_path',return_value=browser) as load:
            helium()
            load.assert_called_once_with(str(ROOT/'session_browser.py'))
            self.assertEqual(browser['current'](), 'aabbcc')
            helium(True)
            self.assertEqual(browser['current'](), '123456')

class AlongsideRecovery(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.api=runpy.run_path(str(ROOT/'session_update.py'))
        self.path=self.root/'config'
        self.path.write_bytes(b'old')
        self.pending={}

    def test_backup(self):
        self.api['backup_files'](self.root,{Path('nested/cfg'):b'old'})
        data=json.loads((self.root/'checksums.json').read_text())
        self.assertEqual(data,dict(version=1,files={'nested/cfg':self.api['sha'](b'old')}))
        self.assertEqual((self.root/'nested/cfg').read_bytes(),b'old')

    def test_interrupt_after_replace(self):
        replace=Path.replace
        def interrupt(src,dst):
            replace(src,dst)
            raise KeyboardInterrupt
        with patch.object(Path,'replace',interrupt), self.assertRaises(KeyboardInterrupt):
            self.api['replace_checked'](self.path,b'old',b'new',self.pending)
        self.api['undo_files'](self.pending)
        self.assertEqual(self.path.read_bytes(),b'old')

    def test_preserve_edits(self):
        write=self.api['replace_checked']
        with self.assertRaises(RuntimeError):
            write(self.path,b'other',b'new',self.pending)
        write(self.path,b'old',b'new',self.pending)
        self.path.write_bytes(b'external')
        self.api['undo_files'](self.pending)
        self.assertEqual(self.path.read_bytes(),b'external')

    def test_new_and_existing(self):
        other=self.root/'other'
        self.api['replace_checked'](other,None,b'new',self.pending)
        self.api['undo_files'](self.pending)
        self.assertFalse(other.exists())
        with self.assertRaises(RuntimeError):
            self.api['replace_checked'](self.path,None,b'new',{})
