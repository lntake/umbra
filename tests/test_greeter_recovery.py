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
setup = source[source.index("start_localsend() {"):source.index("if [[ $mode == direct ]]; then\n    start_localsend")]
startup = source[source.index("stage='greetd configuration'"):]
fixture = r"""
backup=$PWD/backup
mkdir "$backup"
candidate=$PWD/candidate
echo original >live
cp live backup/config.toml
echo enabled >candidate
target=multi-user.target
widgets=send
case $scenario in
    conflict) echo external >live ;;
    skip) widgets=none ;;
esac
sudo() {
    case $1 in
        install) cp "$8" "$9" ;;
        test|cmp|cp|mv) "$@" ;;
        systemctl)
            echo "$*" >>events
            if [[ $2 == enable ]]; then
                case $scenario in
                    edited) echo external >live ;;
                    linked) rm live; ln -s backup/config.enabled live ;;
                esac
            fi ;;
        journalctl) : ;;
        *) exit 90 ;;
    esac
}
systemctl() { [[ $scenario == ok || $scenario == skip || $scenario == busy ]]; }
systemd-run() { echo schedule >>events; [[ $scenario != busy ]]; }
pgrep() { echo probe >>events; }
sleep() { :; }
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
        self.assertEqual(value, "original")
        for action in ("disable --now", "set-default multi-user.target", "start getty"):
            self.assertIn(action, events)
        self.assertNotIn("schedule", events)

    def test_changes_during_startup(self):
        for scenario, expected in (("edited","external"), ("linked","enabled")):
            value, events, error = self.simulate(scenario)
            self.assertEqual(value, expected)
            self.assertIn("Preserving unexpected", error)
            self.assertNotIn("schedule", events)

    def test_schedule_only_after_probes(self):
        for scenario in ("ok", "skip", "busy"):
            value, events, error = self.simulate(scenario, 0)
            self.assertEqual(value, "enabled")
            self.assertNotIn("disable", events)
            self.assertEqual(events.splitlines()[2:], ["probe"]*2 + (["schedule"] if scenario != "skip" else []))
            self.assertEqual("not scheduled" in error, scenario == "busy")
