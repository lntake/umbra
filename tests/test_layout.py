"""Isolated installer checks using temporary paths and simulated Git and Umbriel."""
import os
from pathlib import Path
import runpy
import shutil
import tempfile
import unittest
from unittest.mock import patch


class Layout(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        self.base = Path(temp.name)
        self.root = self.base / "checkout"
        self.cfg = self.base / "config"
        self.state = self.base / "state"
        self.profile = self.base / "external.toml"
        self.profile.write_text('[output."eDP-1"]\nscale = 1.25\n')
        self.original = '[output."DP-1"]\nscale = 1.0\n'
        (self.root / "umbriel").mkdir(parents=True)
        (self.root / "noctalia").mkdir()
        for f in ("umbriel/config.toml", "umbriel/personal.py", "umbriel/bindings.toml",
                  "noctalia/94-polkit.toml"):
            (self.root / f).touch()
        self.output = Path("umbriel/outputs.toml")
        (self.root/self.output).write_text(self.original)
        shutil.copy(Path(__file__).resolve().parents[1]/"desktop.py", self.root)
        env = dict(XDG_CONFIG_HOME=str(self.cfg), XDG_STATE_HOME=str(self.state))
        with patch.dict(os.environ, env):
            self.api = runpy.run_path(str(self.root/"desktop.py"))
        self.checked = []

    def run_command(self, *args, **kwargs):
        if args[0] == "git":
            return "abc" if args[1] == "rev-parse" else ""
        self.assertEqual(args, ("umbriel", "config", "validate"))
        directory = Path(kwargs.get("env", {}).get("XDG_CONFIG_HOME", self.cfg))
        self.checked.append((directory/self.output).read_text())
        return "ok"

    def invoke(self, action, profile=None):
        fn = self.api[action]
        with patch.dict(fn.__globals__, run=self.run_command), patch("os.getuid", return_value=1000):
            if action == "rollback":
                return fn()
            self.api["with_layout"](fn, profile)

    def test_automatic_layout_preserves_private_file(self):
        (self.root/self.output).write_text('# automatic')
        dest = self.cfg/self.output
        dest.parent.mkdir(parents=True)
        dest.write_text(self.profile.read_text())
        inode = dest.stat().st_ino
        self.invoke("deploy")
        self.assertEqual(dest.stat().st_ino, inode)
        self.assertEqual(dest.read_text(), self.profile.read_text())
        self.assertIn(self.profile.read_text(), self.checked)

    def test_automatic_layout_redeploy(self):
        (self.root/self.output).write_text('# automatic')
        self.invoke("deploy")
        self.invoke("deploy")
        self.assertEqual((self.cfg/self.output).read_text(), '# automatic')

    def test_validate(self):
        self.invoke("validate")
        self.invoke("validate", self.profile)
        self.assertEqual(self.checked, [self.original, self.profile.read_text()])
        self.assertFalse(self.cfg.exists())
        self.assertFalse(self.state.exists())

    def test_rollback(self):
        dest = self.cfg/self.output
        dest.parent.mkdir(parents=True)
        dest.write_text("previous")
        self.invoke("deploy", self.profile)
        self.assertEqual(self.checked, [self.profile.read_text()] * 2)
        self.assertEqual((self.root/self.output).read_text(), self.original)
        self.invoke("rollback")
        self.assertEqual(dest.read_text(), "previous")
        self.assertFalse((self.cfg/"noctalia/94-polkit.toml").exists())

    def test_missing_hashes_never_delete_later_files(self):
        self.invoke("deploy", self.profile)
        backup = next((self.state/"umbra-backups").glob("tmp*"))
        hashes = backup/"deployed.json"
        hashes.unlink()
        dest = self.cfg/self.output
        dest.write_text("later edit")
        with self.assertRaisesRegex(SystemExit, "Incomplete or unknown backup version"):
            self.invoke("rollback")
        self.assertEqual(dest.read_text(), "later edit")
        self.assertTrue((self.cfg/"umbriel/config.toml").exists())
        hashes.symlink_to(backup/"missing")
        with self.assertRaisesRegex(SystemExit, "Invalid backup metadata"):
            self.invoke("rollback")

    def test_reject_unrelated_monitor_settings(self):
        for extra in ('[general]\nautostart=["extra"]', '[keybinds]', '[include]'):
            self.profile.write_text(self.original + extra)
            with self.assertRaisesRegex(SystemExit, "Monitor profiles"):
                self.invoke("deploy", self.profile)
        self.assertFalse(self.cfg.exists())
        self.assertFalse(self.state.exists())

    def test_invalid(self):
        for text in ("snapshot_version = 2", '[general]\nxwayland_primary_output="DP-2"\n[output.DP-1]'):
            self.profile.write_text(text)
            with self.assertRaises(SystemExit):
                self.invoke("deploy", self.profile)
        self.assertFalse(self.cfg.exists())
        self.assertFalse(self.state.exists())


if __name__ == "__main__":
    unittest.main()
