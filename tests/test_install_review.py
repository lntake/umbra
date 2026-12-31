"""Run only the installer menus and review. Mock repository discovery."""
from pathlib import Path
import subprocess
import unittest

root = Path(__file__).resolve().parents[1]
source = (root/'install.sh').read_text()
menus = source[source.index('choose() {'):source.index('console_available() {')]
review = source[source.index('if ! review_install'):source.index('if [[ -n $browser_package')]

class Review(unittest.TestCase):
    def run_menu(self, answers, confirmation, plugins=''):
        script = 'set -eu\nsource ./keyring.sh\nconsole=/dev/tty2\nunset SSH_CONNECTION\npacman() { return 1; }\n' + menus + """
greeter_theme=auto
widgets=none
packages=()
if [[ $profile != minimal ]]; then
    source ./community.sh
    choose_widgets
fi
""" + review + 'echo ACCEPTED'
        result = subprocess.run(['bash','-c',script],cwd=root,text=True,capture_output=True,
                                input=answers+plugins+confirmation,check=True)
        return result.stdout.split('===== Review installation =====')[1]

    def test_default_and_cancellation(self):
        for reply in ('','\n','n\n','other\n'):
            summary=self.run_menu('\n'*5,reply,'\n'*6)
            self.assertIn('Enabled plugins\n  Umbriel Settings\n  Umbriel Keybinds\nSkipped plugins\n  Cat\n  To Do\n  Sticky Notes\n  LocalSend Plus',summary)
            self.assertNotIn('ACCEPTED',summary)
            self.assertIn('allow 3–5 minutes',summary)
            self.assertNotIn('LocalSend Plus may take longer',summary)
            self.assertIn('Cancelled before package changes.',summary)
        for marker in ('git clone','sudo pacman -Syu'):
            self.assertLess(source.index('if ! review_install'),source.index(marker))

    def test_all_plugins(self):
        summary=self.run_menu('3\n\n\n1\n2\n1\n','YES\n','1\n'*6)
        for name in ('Personal','Alacritty','US','LocalSend Plus','Orbit, 30 FPS','ACCEPTED'):
            self.assertIn(name,summary)
        self.assertIn('Skipped plugins\n  None',summary)
        self.assertIn('allow 3–5 minutes',summary)
        self.assertIn('LocalSend Plus may take longer',summary)

    def test_minimal(self):
        summary=self.run_menu('1\n1\n2\n3\n','y\n')
        for text in ('Minimal','Swedish','can end your tty1 session','Noctalia Greeter now and at boot','Not offered','ACCEPTED'):
            self.assertIn(text,summary)
        self.assertNotIn('Skipped plugins',summary)
        self.assertNotIn('allow 3–5 minutes',summary)

    def test_all_skipped(self):
        summary=self.run_menu('\n'*5,'y\n','2\n'*6)
        self.assertNotIn('allow 3–5 minutes',summary)
        self.assertIn('Enabled plugins\n  None\nSkipped plugins\n  Umbriel Settings',summary)

class BrowserChoice(unittest.TestCase):
    def menu(self, profile='personal', available=True, installed='', keys='\n\n'):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            if installed:
                (Path(d)/(installed+'.desktop')).touch()
            pick=menus[menus.index('helium_entry() {'):menus.index('orbit=no')]
            pick=pick.replace('/usr/share/applications/',d+'/')
            script='set -eu\n'+menus[:menus.index('review_install() {')]+"""
profile=$1
available=$2
pacman() { [[ $available == True && $* == '-Si cachyos/helium-browser-bin' ]]; }
""" + pick + 'echo "$browser|$browser_package|$helium_sync"'
            return subprocess.run(['bash','-c',script,'test',profile,str(available)],
                input=keys,capture_output=True,text=True,check=True).stdout.splitlines()[-1]

    def test_personal_default(self):
        self.assertEqual(self.menu(),'helium|cachyos/helium-browser-bin|Enable')
        self.assertEqual(self.menu(keys='\n1\n'),'helium|cachyos/helium-browser-bin|Enable')

    def test_other_profiles(self):
        for profile in ('minimal','recommended'):
            self.assertEqual(self.menu(profile),'firefox|firefox|Skip')
            self.assertEqual(self.menu(profile,keys='4\n\n'),'helium|cachyos/helium-browser-bin|Enable')
            self.assertEqual(self.menu(profile,keys='4\n2\n'),'helium|cachyos/helium-browser-bin|Skip')
        self.assertEqual(self.menu(keys='2\n'),'chromium|chromium|Skip')
        self.assertEqual(self.menu(keys='3\n'),'none||Skip')

    def test_fallback_and_existing_browser(self):
        self.assertEqual(self.menu(available=False),'firefox|firefox|Skip')
        for name in ('helium','helium-browser'):
            self.assertEqual(self.menu(available=False,installed=name),'helium||Enable')
