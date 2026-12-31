from pathlib import Path
import io,tempfile,unittest,sys,tomllib
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import first_login as f
import guided

class FirstLogin(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home=Path(tmp.name)
        state=home/'.local/state/noctalia'
        self.enterContext(patch.multiple(f,home=home,state=state))
        self.data=state/'data/localsend-plus'
        self.data.mkdir(parents=True)
        for key,value in [('auto_accept','off'),('visibility','hidden')]:
            (self.data/(key+'.json')).write_text(f.json.dumps(dict(setting=value,mode=value)))
        self.root=state/'plugins/materialized/community/localsend-plus'
        self.src=self.root/'controller'
        self.src.mkdir(parents=True)
        (self.root/'plugin.toml').write_text('id="0rgl/localsend-plus"\nversion="1.5.1"')
        (self.src/'update.sh').write_text('exit 0')
        self.enterContext(patch.object(f,'controller_hash',f.digest(self.src)))
        self.run_cmd=self.enterContext(patch.object(f.sp,'run'))
        self.enterContext(patch.object(f,'daemon',return_value=True))
    def test_missing_configuration_is_not_a_pass(self):
        result=f.sp.Popen([sys.executable,'-IB',f.__file__],env={'HOME':str(f.home)},
                          stdout=f.sp.PIPE,stderr=f.sp.PIPE,text=True)
        output,error=result.communicate(timeout=10)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('No guided bar configuration',error)
        self.assertNotIn('PASS',output)
    def test_new_plugin_version_same_controller(self):
        (self.root/'plugin.toml').write_text('id="0rgl/localsend-plus"\nversion="2.0.0"')
        f.build()
        self.assertTrue(self.run_cmd.called)

    def test_build(self):
        f.build()
        self.assertEqual(self.run_cmd.call_args.args[0][-1],str(self.src/'update.sh'))
    def test_notification_failure_does_not_abort_setup(self):
        self.run_cmd.side_effect=[f.sp.TimeoutExpired('noctalia',3),None,FileNotFoundError()]
        f.setup()
        self.assertEqual(self.run_cmd.call_args_list[1].args[0][-1],str(self.src/'update.sh'))
        self.assertIn('ready',self.run_cmd.call_args.args[0][-1])

    def test_failed_build_preserves_error(self):
        self.run_cmd.side_effect=[None,f.sp.CalledProcessError(1,'systemd-run'),None]
        self.assertRaises(f.sp.CalledProcessError,f.setup)
        self.assertIn('incomplete',self.run_cmd.call_args.args[0][-1])

    def test_changed_privacy_during_build(self):
        with patch.object(f,'privacy',side_effect=[True,True,True,False]):
            self.assertRaisesRegex(SystemExit,'settings changed',f.setup)
        self.assertIn('incomplete',self.run_cmd.call_args.args[0][-1])

    def test_verification_during_setup(self):
        with patch.object(f,'values',return_value=[f.plugin]), \
             patch.object(f,'daemon',side_effect=[False, True]), \
             patch.object(f,'setup_active',return_value=True), \
             patch('sys.stdout',new_callable=io.StringIO) as output:
            f.verify({},[f.plugin])
            self.assertIn('still running',output.getvalue())
            self.assertIn('PASS session',output.getvalue())

    def test_changed(self):
        (self.src/'update.sh').write_text('exit 1')
        self.assertRaises(SystemExit,f.build)
        self.run_cmd.assert_not_called()
    def test_privacy(self):
        self.assertTrue(f.privacy())
        (self.data/'auto_accept.json').write_text('{"setting":"off","mode":"everyone"}')
        self.assertFalse(f.privacy())
    def test_missing_recommended_widgets(self):
        cfg=tomllib.loads(guided.bar(['settings','keys']))
        def lookup(k):
            if k=='plugins.enabled':return []
            return [x for x in cfg['bar']['default'][k.split('.')[-1]] if x not in ('umbra_settings','umbra_keys')]
        with patch.object(f,'values',side_effect=lookup),patch('sys.stderr',new_callable=io.StringIO) as err:
            f.verify(cfg,[guided.PLUGINS['settings'],guided.PLUGINS['keys']])
            self.assertIn('WARNING: Umbriel Settings',err.getvalue())
            self.assertIn('WARNING: Umbriel Keybinds',err.getvalue())
            self.assertRaises(SystemExit,f.verify,cfg,[guided.PLUGINS['settings'],f.plugin])
    def test_session(self):
        cfg=tomllib.loads(guided.bar(list(guided.PLUGINS)))
        keys=['bar.default.'+k for k in ('start','center','end')]
        answers=dict(zip(keys,cfg['bar']['default'].values()))
        answers['plugins.enabled']=list(guided.PLUGINS.values())
        with patch.object(f,'values',side_effect=answers.get):
            f.verify(cfg,[f.plugin])
            answers['plugins.enabled']=[]
            self.assertRaises(SystemExit,f.verify,cfg,[f.plugin])
            answers[keys[0]]=[]
            self.assertRaises(SystemExit,f.verify,cfg,[])
if __name__=='__main__': unittest.main()
