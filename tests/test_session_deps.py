"""Simulate the alongside transaction with isolated commands and files."""
from pathlib import Path
import subprocess, tempfile, unittest

ROOT = Path(__file__).resolve().parents[1]

class Dependencies(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.log = self.root/'log'
        self.script = (ROOT/'session-deps.sh').read_text().replace('/usr/',tmp.name+'/')
        (self.root/'bin').mkdir()
        self.tool('pacman', '''
echo "$*" >> "$LOG"
case $1 in
    -Sp) printf '%s\\n' "$PLAN"; exit "$RC";;
    -Qq) echo installed;;
    *) exit 99;;
esac''')
        self.tool('sudo','echo "sudo $*" >> "$LOG"; exit "$SUDO_RC"')
        self.tool('systemctl','echo "systemctl $*" >> "$LOG"')
        for cmd in ('grep','flock','xdg-open'):
            if cmd=='grep':
                (self.root/'bin'/cmd).symlink_to('/usr/bin/grep')
            else:
                self.tool(cmd)

    def tool(self,name,body='exit 0'):
        path=self.root/'bin'/name
        path.write_text('#!/bin/bash\n'+body+'\n')
        path.chmod(0o755)

    def invoke(self,profile='standard',mode='install',answer='yes',ok=True,options=(),**env):
        values=dict(PATH=str(self.root/'bin'), LOG=str(self.log), PLAN='umbriel', RC='0', SUDO_RC='0')
        values.update(env)
        result=subprocess.run(['/usr/bin/bash','-c',self.script,'deps',mode,profile,*options],
                              input=answer+'\n',text=True,capture_output=True,env=values)
        self.assertEqual(result.returncode==0,ok,result)
        return result.stdout

    def test_plan_and_decline_are_read_only(self):
        self.assertIn('umbriel noctalia luciole kitty',self.invoke(mode='plan'))
        for answer in ('','no','unexpected'):
            self.invoke(answer=answer,ok=False)
        self.assertFalse(self.log.exists())

    def test_optional_settings_dependencies(self):
        self.invoke(options=('settings',))
        self.assertIn('python-tomlkit libnotify',self.log.read_text())
        self.tool('python')
        self.tool('notify-send')
        self.log.unlink()
        self.invoke(options=('settings',))
        self.assertNotIn('python-tomlkit',self.log.read_text())

    def test_existing_desktop(self):
        for cmd in ('start-umbriel','umbriel','noctalia','luciole','kitty'):
            self.tool(cmd)
        entry=self.root/'share/wayland-sessions/umbriel.desktop'
        entry.parent.mkdir(parents=True)
        entry.touch()
        self.invoke()
        self.assertFalse(self.log.exists())
        self.invoke('personal',PLAN='alacritty')
        self.assertTrue(self.log.read_text().endswith('pacman -S --needed -- alacritty\n'))

    def test_profiles(self):
        for profile,expected in [('bootstrap','python'),('import','umbriel noctalia'),
                                 ('standard','umbriel noctalia luciole kitty'),
                                 ('personal','umbriel noctalia luciole alacritty')]:
            self.log.unlink(missing_ok=True)
            self.invoke(profile)
            lines=self.log.read_text().splitlines()
            self.assertEqual(lines[0],"-Sp --needed --print-format %n -- "+expected)
            self.assertEqual(lines[2],f"sudo -- {self.root}/bin/pacman -S --needed -- "+expected)
            self.assertEqual(lines[3:],[] if profile=='bootstrap' else ['systemctl --user daemon-reload'])

    def test_stop_before_sudo(self):
        for case in (dict(RC='1'),dict(PLAN='libfoo\ninstalled'),dict(PLAN='')):
            self.invoke(ok=False,**case)
        self.assertNotIn('sudo',self.log.read_text())

    def test_transaction_failed(self):
        self.invoke(ok=False,SUDO_RC='1')
        self.assertNotIn('systemctl',self.log.read_text())

    def test_orbit_transaction(self):
        for package in ('--overwrite','unrelated'):
            self.invoke('orbit',options=(package,),ok=False)
        self.assertFalse(self.log.exists())
        self.invoke('orbit',options=('gcc',),PLAN='gcc\ninstalled',ok=False)
        self.assertNotIn('sudo',self.log.read_text())
        self.invoke('orbit',options=('make','libpng'),PLAN='make\nlibpng')
        self.assertTrue(self.log.read_text().endswith('pacman -S --needed -- make libpng\n'))
