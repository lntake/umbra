"""Fresh greetd tests with a temporary PAM directory and no privilege changes."""
from pathlib import Path
import tempfile, subprocess, unittest

root = Path(__file__).resolve().parents[1]
stock = """#%PAM-1.0

auth       required     pam_securetty.so
auth       requisite    pam_nologin.so
auth       include      system-local-login
account    include      system-local-login
session    include      system-local-login
"""

class Keyring(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.pam = self.d/'greetd'
        for name in ('system-auth','system-login','system-local-login','module'):
            (self.d/name).touch()
        self.script = """set -eu
HOME=$PWD
backup=$PWD/backup
mkdir "$backup"
packages=()
pacman() { if [[ $1 == -Qq ]]; then echo "${fixture_pkg:-base}"; else echo greetd; fi; }
busctl() { echo "${provider:-org.example}"; }
choose() { echo "${answer:-1}"; }
sudo() { command "$@"; }
stat() { echo 0:1; }
""" + (root/'keyring.sh').read_text().replace('/etc/pam.d/', './').replace(
            '/usr/lib/security/pam_gnome_keyring.so','./module').replace('! -w $pam_file','-f $pam_file')

    def check_script(self, body):
        result = subprocess.run(['bash','-c',self.script+'\n'+body], cwd=self.d,
                                text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr+result.stdout)

    def test_choice(self):
        self.check_script('choose_keyring; [[ $install_keyring == yes && ${packages[*]} == "gnome-keyring libsecret" ]]')

    def test_skip(self):
        self.check_script('answer=2; choose_keyring; [[ $keyring == Skipped && ${#packages[@]} == 0 ]]')

    def test_existing(self):
        for setup in ('fixture_pkg=kwallet','fixture_pkg=gnome-keyring','fixture_pkg=oo7',
                      'provider=org.freedesktop.secrets','mkdir -p .local/share/keyrings',
                      'echo "auth optional pam_kwallet5.so" >system-auth','touch greetd',
                      'busctl(){ return 1; }'):
            with self.subTest(setup=setup):
                self.check_script(setup+'\nchoose_keyring; [[ $install_keyring == no && ${#packages[@]} == 0 ]]')
                (self.d/'backup').rmdir()
                (self.d/'system-auth').write_text('')
                keys=self.d/'.local/share/keyrings'
                if keys.exists(): keys.rmdir()
                self.pam.unlink(missing_ok=True)

    def test_install_restore(self):
        self.pam.write_text(stock)
        self.check_script('enable_keyring; undo_keyring')
        self.assertEqual(self.pam.read_text(),stock)
        enabled=(self.d/'backup/pam.enabled').read_text()
        self.assertEqual(enabled,stock.replace('account    include',
            'auth       optional     pam_gnome_keyring.so\naccount    include')+
            'session    optional     pam_gnome_keyring.so auto_start\n')

    def test_preserve_edits(self):
        self.pam.write_text(stock)
        self.check_script('enable_keyring; echo "# later" >>greetd; ! undo_keyring; [[ $(tail -1 greetd) == "# later" ]]')

    def test_unexpected_rules(self):
        self.pam.write_text(stock+'auth required pam_deny.so\n')
        self.check_script('if enable_keyring; then exit 1; fi; [[ $pam_pending == 0 ]]')
        self.assertTrue(self.pam.read_text().endswith('pam_deny.so\n'))

    def test_missing_module(self):
        self.pam.write_text(stock)
        self.check_script('rm module; if enable_keyring; then exit 1; fi; [[ $pam_pending == 0 ]]')

    def test_changed_inherited_stack(self):
        self.pam.write_text(stock)
        self.check_script('echo "session optional pam_gnome_keyring.so auto_start" >system-auth; if enable_keyring; then exit 1; fi')
        self.assertEqual(self.pam.read_text(),stock)

    def test_scope(self):
        script=(root/'install.sh').read_text()
        self.assertLess(script.index('[[ $route == fresh ]]'),script.index('source ./keyring.sh'))
        self.assertIn('    choose_keyring\nfi\nwidgets=none',script)
        self.assertLess(script.index('if ! review_install'),script.index('enable_keyring ||'))
        self.assertLess(script.index('enable_keyring ||'),script.index('sudo systemctl enable --now greetd'))
        self.assertIn('undo_keyring ||',script)
