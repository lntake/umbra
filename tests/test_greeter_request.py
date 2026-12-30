import os,runpy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,Mock

class Greeter(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        with patch.dict(os.environ, HOME=tmp.name, XDG_STATE_HOME=tmp.name):
            self.request=runpy.run_path(str(Path(__file__).resolve().parents[1]/'orbit/portal.py'))['request_greeter']
        self.g=self.request.__globals__
        self.ticket=self.g['state']/'greeter-request'
        self.ticket.write_text('once\n')
        self.g.update(session=lambda:True, portable_outputs=lambda:['Virtual-1'],
            native_surface=lambda:True,owned_surface=lambda:'Virtual-1',global_wallpaper=lambda:True,
            mapped=lambda *a:True,wallpaper=lambda:'snapshot',time=Mock(),run=Mock(return_value='snapshot'))
    def test_first_login_build_once(self):
        self.ticket.write_text('once:send\n')
        with patch.object(self.g['sp'], 'run') as launch:
            self.request()
            self.request()
            launch.assert_called_once()
            self.assertEqual(launch.call_args.args[0][-2:], ['first_login.py','--build'])
        self.assertFalse(self.ticket.exists())

    def test_no_build_outside_desktop(self):
        self.ticket.write_text('once:send\n')
        self.g['session'] = lambda:False
        with patch.object(self.g['sp'], 'run') as launch:
            self.request()
            launch.assert_not_called()
        self.assertEqual(self.ticket.read_text(), 'once:send\n')

    def test_build_failure_preserves_static_sync(self):
        self.ticket.write_text('once:send\n')
        self.g['time'].monotonic.return_value=0
        self.g['run'].return_value='color:#241738'
        with patch.object(self.g['sp'], 'run', side_effect=OSError):
            self.request(static=True)
        self.g['run'].assert_called_with('noctalia','msg','greeter-sync')
        self.assertFalse(self.ticket.exists())

    def test_once(self):
        self.request()
        self.request()
        self.assertFalse(self.ticket.exists())
        self.g['run'].assert_called_with('noctalia','msg','greeter-sync')
        self.assertEqual(self.g['run'].call_count,3)
    def test_automatic(self):
        self.ticket.write_text('auto\n')
        self.g['run'].side_effect=['snapshot','snapshot','','','true']
        self.request()
        self.g['run'].assert_any_call('noctalia','msg','config-set','shell.greeter_sync.auto_sync','true')
        self.assertFalse(self.ticket.exists())
    def test_static_once(self):
        self.g["time"].monotonic.return_value=0
        self.g['run'].return_value='color:#241738'
        self.request(static=True)
        self.g['run'].assert_called_with('noctalia','msg','greeter-sync')
        self.assertFalse(self.ticket.exists())
    def test_default(self):
        self.ticket.unlink()
        self.request()
        self.g['run'].assert_not_called()
    def test_disabled(self):
        self.g['global_wallpaper']=lambda:False
        self.request()
        self.g['run'].assert_not_called()
    def test_different(self):
        self.g['run'].return_value='other'
        self.request()
        self.assertTrue(self.ticket.exists())
    def test_cancel(self):
        self.g['run'].side_effect=['snapshot','snapshot',RuntimeError('declined')]
        with self.assertRaises(RuntimeError): self.request()
        self.request()
        self.assertFalse(self.ticket.exists())
    def test_session(self):
        self.g['session']=lambda:False
        self.request()
        self.g['run'].assert_not_called()
if __name__=='__main__': unittest.main()
