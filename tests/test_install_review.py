"""Run only the installer menus and review. Never invoke package commands."""
from pathlib import Path
import subprocess
import unittest

root = Path(__file__).resolve().parents[1]
source = (root/'install.sh').read_text()
menus = source[source.index('choose() {'):source.index('free_console() {')]
review = source[source.index('if ! review_install'):source.index('choices="$choices:')]

class Review(unittest.TestCase):
    def run_menu(self, answers, confirmation, plugins=''):
        script = 'set -eu\nsource ./keyring.sh\nconsole=/dev/tty2\nunset SSH_CONNECTION\n' + menus + """
greeter_theme=no
if [[ $mode == greeter ]]; then greeter_theme=auto; fi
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
            summary=self.run_menu('\n'*6,reply,'\n'*6)
            self.assertIn('Enabled plugins\n  Umbriel Settings\n  Umbriel Keybinds\nSkipped plugins\n  Cat\n  To Do\n  Sticky Notes\n  LocalSend Plus',summary)
            self.assertNotIn('ACCEPTED',summary)
            self.assertIn('Cancelled before package changes.',summary)
        for marker in ('git clone','sudo pacman -Syu'):
            self.assertLess(source.index('if ! review_install'),source.index(marker))

    def test_all_plugins(self):
        summary=self.run_menu('3\n\n\n1\n2\n1\n1\n','YES\n','1\n'*6)
        for name in ('Personal','Alacritty','US','LocalSend Plus','Orbit, 30 FPS','ACCEPTED'):
            self.assertIn(name,summary)
        self.assertIn('Skipped plugins\n  None',summary)

    def test_minimal(self):
        summary=self.run_menu('1\n1\n2\n3\n2\n','y\n')
        for text in ('Minimal','Swedish','Direct launch','Not offered','ACCEPTED'):
            self.assertIn(text,summary)
        self.assertNotIn('Skipped plugins',summary)

    def test_all_skipped(self):
        summary=self.run_menu('\n'*6,'y\n','2\n'*6)
        self.assertIn('Enabled plugins\n  None\nSkipped plugins\n  Umbriel Settings',summary)
