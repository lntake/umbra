"""Non-plugin fresh profiles, with external validators simulated."""
import itertools, runpy, tempfile, tomllib, unittest, os
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]

class FreshOptions(unittest.TestCase):
    def test_guided_combinations(self):
        old=Path.cwd()
        self.addCleanup(os.chdir,old)
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/cfg'),patch('subprocess.run'):
            api=runpy.run_path(str(ROOT/'desktop.py'))['portable'].__globals__
            for profile,preset,layout,browser,mode in itertools.product(
                ('minimal','recommended','personal'),('standard','personal'),('us','se'),
                ('firefox','chromium','none','helium','helium-browser'),('auto','once')):
                for orbit,ocr in itertools.product(('no',) if profile=='minimal' else ('yes','no'),
                                                   ('no',) if preset=='standard' else ('yes','no')):
                    choices=':'.join((profile,layout,browser,orbit,ocr,mode,'none'))
                    def inspect(stage):
                        main=tomllib.loads((stage/'umbriel/config.toml').read_text())
                        self.assertEqual(main['input']['keyboard']['layout'],layout)
                        self.assertEqual('static-greeter' in str(main['general']['autostart']),orbit=='no')
                        self.assertEqual((stage/'umbriel/bindings/orbit.toml').is_file(),orbit=='yes')
                        keys=(stage/f'umbriel/bindings/{preset}.toml').read_text()
                        self.assertEqual(' ocr ' in keys,ocr=='yes')
                        self.assertNotIn('xdg-settings get default-web-browser',keys)
                        if browser!='none':self.assertIn(browser,keys)
                    api['native_validate']=inspect
                    with self.subTest(preset=preset,choices=choices):
                        api['portable']('validate',None,preset,choices)
