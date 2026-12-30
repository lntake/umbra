"""Run the fresh installer startup and cleanup against a disposable directory."""
from pathlib import Path
import subprocess
import tempfile
import unittest

source = (Path(__file__).resolve().parents[1]/"install.sh").read_text()
init = source[source.index("target_changed=0"):source.index("[[ $EUID != 0")]
init = init.replace("config=/etc/greetd/config.toml", "config=$PWD/live")
init = init.replace("source ./greeter-auth.sh", "undo_appearance_sync() { :; }")
init = init.replace("source ./keyring.sh", "undo_keyring() { :; }")
setup = source[source.index("console_available() {"):source.index("[[ ! -e $request && ! -L $request ]] || die")]
startup = source[source.index("stage='greetd configuration'"):]
fixture = r"""
backup=$PWD/backup
mkdir "$backup"
candidate=$PWD/candidate
echo original >live
cp live backup/config.toml
echo enabled >candidate
console=/dev/tty2
loginctl() {
    [[ $scenario != unknown ]] || return 1
    if [[ $scenario == occupied ]]; then echo tty1; fi
    return 0
}
case $scenario in
    local|unverified|bad_target|hangup) console=/dev/tty1 ;;
    remote) console=/dev/pts/4 ;;
esac
target=multi-user.target
helium_sync=Skip
if [[ $scenario == conflict ]]; then echo external >live; fi
sudo() {
    case $1 in
        install) cp "$8" "$9" ;;
        test|cmp|cp|mv) "$@" ;;
        systemctl)
            echo "$*" >>events
            if [[ $2 == start ]]; then
                [[ ! $(trap -p EXIT HUP TERM INT) ]] || exit 89
                if [[ $scenario == hangup ]]; then kill -HUP "$BASHPID"; fi
                if [[ $scenario == failed ]]; then return 1; fi
            fi
            if [[ $2 == enable ]]; then
                case $scenario in
                    edited) echo external >live ;;
                    linked) rm live; ln -s backup/config.enabled live ;;
                esac
            fi ;;
        *) exit 90 ;;
    esac
}
systemctl() { if [[ $1 == get-default ]]; then
    if [[ $scenario == bad_target ]]; then echo multi-user.target; else echo graphical.target; fi
    return 0
fi
[[ $1 == is-enabled && $scenario != unverified ]]
}
"""

class Recovery(unittest.TestCase):
    def simulate(self, scenario, expected=1):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            (root/"events").touch()
            script = "set -Eeuo pipefail\nscenario=$1\n" + init + fixture + setup + startup
            result = subprocess.run(["bash","-c",script,"test",scenario],cwd=work,
                                    text=True,capture_output=True,timeout=5)
            self.assertEqual(result.returncode, expected, result.stderr)
            self.assertFalse((root/"candidate").exists())
            self.assertEqual((root/"live").is_symlink(), scenario == "linked")
            return (root/"live").read_text().strip(), (root/"events").read_text(), result.stderr

    def test_conflict_before_install(self):
        value, events, error = self.simulate("conflict")
        self.assertIn("Configuration changed", error)
        self.assertEqual((value, events), ("external", ""))

    def test_startup_failure(self):
        value, events, _ = self.simulate("failed")
        self.assertEqual(value, "enabled")
        self.assertTrue(events.endswith("systemctl start greetd.service\n"))
        self.assertNotIn("disable",events)

    def test_disconnect_does_not_undo_boot(self):
        value, events, _ = self.simulate("hangup", -1)
        self.assertEqual(value, "enabled")
        self.assertNotIn("disable", events)

    def test_changes_during_startup(self):
        for scenario, expected in (("edited","external"), ("linked","enabled")):
            value, events, error = self.simulate(scenario)
            self.assertEqual(value, expected)
            self.assertIn("Preserving unexpected", error)
            self.assertNotIn("schedule", events)

    def test_deferred(self):
        for scenario in ('occupied', 'unknown'):
            value, events, _ = self.simulate(scenario, 0)
            self.assertEqual(value, 'enabled')
            self.assertEqual(events.splitlines(), ['systemctl set-default graphical.target', 'systemctl enable greetd.service'])

    def test_start_is_last(self):
        for scenario in ('local', 'local2', 'remote'):
            value, events, _ = self.simulate(scenario, 0)
            self.assertEqual(value, 'enabled')
            self.assertEqual(events.splitlines(), ['systemctl set-default graphical.target',
                'systemctl enable greetd.service', 'systemctl start greetd.service'])

    def test_no_parallel_login_path(self):
        for token in ('start-umbriel\n', 'initial_session', 'systemctl reboot', 'mode=direct', 'enable --now greetd'):
            self.assertNotIn(token, source)
        self.assertTrue(source.rstrip().endswith('sudo systemctl start greetd.service'))

    def test_bad_target_no_handoff(self):
        value, events, _ = self.simulate('bad_target')
        self.assertEqual(value, 'original')
        self.assertNotIn('start greetd', events)

    def test_failed_enablement_preserves_console(self):
        value, events, _ = self.simulate('unverified')
        self.assertEqual(value, 'original')
        self.assertIn('disable greetd.service', events)
        self.assertNotIn('--now', events)
        self.assertNotIn('getty', events)
