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
