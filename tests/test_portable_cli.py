"""Public-only CLI integration. Requires Git and the native Umbriel validator."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Portable(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = self.home = Path(tmp.name)
        repo = self.repo = home / "repo"
        self.cfg = home / "cfg/umbriel"
        self.main = self.cfg / "config.toml"
        self.layout = self.cfg / "outputs.toml"
        self.latest = home / "state/umbra-backups/latest"
        self.env = dict(HOME=str(home), PATH=os.environ["PATH"], XDG_CONFIG_HOME=str(home/"cfg"),
                        XDG_STATE_HOME=str(home/"state"), GIT_CONFIG_NOSYSTEM="1")
        shutil.copytree(ROOT/"umbriel/portable", repo/"umbriel/portable")
        shutil.copy(ROOT/"umbriel/personal.py", repo/"umbriel")
        shutil.copytree(ROOT/"noctalia", repo/"noctalia")
        shutil.copy(ROOT/"desktop.py", repo)
        for args in (["init"], ["add", "."], ["-c", "user.name=Test", "-c",
                     "user.email=test@example.invalid", "commit", "-m", "fixture"]):
            subprocess.run(["git", *args], cwd=repo, env=self.env, check=True, capture_output=True)

    def cli(self, *args, fail=False, script=None):
        cmd = ["-c", script] if script else [self.repo/"desktop.py"]
        result = subprocess.run([sys.executable, "-IB", *cmd, *args], cwd=self.home,
                                env=self.env, capture_output=True, text=True)
        self.assertEqual(bool(result.returncode), fail, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_fresh_repeat_rollback(self):
        self.cli("validate")
        self.assertFalse(self.cfg.exists())
        self.cli("deploy")
        self.assertIn("bindings/standard.toml", self.main.read_text())
        self.assertTrue((self.cfg/"bindings/orbit.toml").is_file())
        self.assertFalse(self.layout.exists())
        self.assertFalse((self.cfg/"personal.py").exists())
        pointer = self.latest.read_bytes()
        stamp = self.main.stat().st_ino
        self.cli("deploy")
        self.assertEqual(pointer, self.latest.read_bytes())
        self.assertEqual(stamp, self.main.stat().st_ino)
        self.cli("rollback")
        self.assertFalse(any(f.is_file() for f in self.cfg.rglob("*")))

    def test_personal_and_preserved_layout(self):
        self.cfg.mkdir(parents=True)
        layout = '[output."eDP-1"]\nscale = 1.25\n'
        self.layout.write_text(layout)
        self.cli("deploy", "--preset", "personal")
        self.assertTrue((self.cfg/"personal.py").exists())
        self.assertTrue((self.cfg/"bindings/orbit.toml").is_file())
        self.cli("deploy")
        self.assertIn("bindings/personal.toml", self.main.read_text())
        self.cli("deploy", "--preset", "standard")
        self.assertIn("bindings/standard.toml", self.main.read_text())
        self.cli("rollback")
        self.assertIn("bindings/personal.toml", self.main.read_text())
        self.assertEqual(layout, self.layout.read_text())

    def test_explicit(self):
        p = self.home/"profile"
        p.write_text('[output."eDP-1"]\nscale = 1.25\n')
        self.cfg.mkdir(parents=True)
        self.layout.write_text("[output.DP-1]")
        self.cli("deploy", "--monitors", "profile")
        self.assertEqual(p.read_bytes(), self.layout.read_bytes())
        self.cli("rollback")
        self.assertEqual("[output.DP-1]", self.layout.read_text())

    def test_invalid_profiles(self):
        p = self.home/"profile"
        for value in (None, "[bad", "[general]", '[output.DP-1]\n[general]\nautostart=["extra"]',
                       '[general]\nxwayland_primary_output="DP-2"\n[output.DP-1]'):
            if value is not None:
                p.write_text(value)
            self.cli("deploy", "--monitors", "profile", fail=True)
        p.write_text("[output.DP-1]")
        (self.home/"link").symlink_to(p)
        self.cli("deploy", "--monitors", "link", fail=True)
        self.assertFalse(self.latest.exists())
        self.assertFalse(self.cfg.exists())

    def test_conflicts(self):
        self.cfg.mkdir(parents=True)
        self.main.write_text("# existing user config")
        self.cli("deploy", fail=True)
        self.assertEqual(self.main.read_text(), "# existing user config")
        self.main.unlink()
        self.layout.write_text("[malformed")
        self.cli("deploy", fail=True)
        self.layout.unlink()
        (self.cfg/"bindings").symlink_to(self.home)
        self.cli("deploy", fail=True)
        self.assertFalse(self.latest.exists())
        self.assertFalse((self.home/"standard.toml").exists())

    def test_hard_stop(self):
        script = f"""
import os, sys
sys.path.insert(0, {str(self.repo)!r})
import desktop as d
orig = d.copy
def stop(src, dst, **kw):
    if dst == d.cfg/d.main_file:
        os._exit(77)
    orig(src, dst, **kw)
d.copy = stop
d.portable('deploy', None, None)
"""
        self.cli(script=script, fail=True)
        self.assertTrue((self.cfg/"bindings/orbit.toml").is_file())
        self.assertFalse(self.main.exists())
        self.cli("rollback")
        self.assertFalse(any(f.is_file() for f in self.cfg.rglob("*")))

    def test_missing_source_and_custom_binding(self):
        self.cli("deploy")
        keys = self.cfg/"bindings/standard.toml"
        keys.write_text("# custom")
        latest = self.latest.read_bytes()
        self.cli("deploy", fail=True)
        self.assertEqual(keys.read_text(), "# custom")
        self.assertEqual(latest, self.latest.read_bytes())
        (self.repo/"umbriel/portable/bindings/standard.toml").unlink()
        self.cli("validate", fail=True)

    def test_rollback_preflights_later_edits(self):
        self.cli("deploy")
        keys = self.cfg/"bindings/standard.toml"
        self.main.write_text("# user edit")
        self.assertIn("Preserve later edit", self.cli("rollback", fail=True))
        self.assertTrue(keys.is_file())
        self.assertEqual(self.main.read_text(), "# user edit")
        self.main.rename(self.home/"saved")
        self.cli("rollback")
        self.assertFalse(keys.exists())

    def test_failures(self):
        self.cfg.mkdir(parents=True)
        self.layout.write_text("[output.DP-1]")
        (self.home/"profile").write_text("[output.DP-2]")
        for fault in ("copy", "validate"):
            script = f"""
import sys
sys.path.insert(0, {str(self.repo)!r})
import desktop as d
orig_copy, orig_run = d.copy, d.run
def copy(src, dst, **kw):
    if dst == d.cfg/d.main_file and {fault!r} == 'copy':
        raise KeyboardInterrupt('injected')
    orig_copy(src, dst, **kw)
def run(*a, **kw):
    if a[0]=='umbriel' and not kw:
        raise RuntimeError('injected')
    return orig_run(*a, **kw)
d.copy, d.run = copy, run
d.portable('deploy', d.invocation_dir/'profile', None)
"""
            self.assertIn("Reverted deployment writes", self.cli(script=script, fail=True))
            self.assertFalse(self.main.exists())
            self.assertEqual(self.layout.read_text(), "[output.DP-1]")
            self.assertFalse((self.cfg/"bindings/orbit.toml").exists())
            self.assertFalse(self.latest.exists())


if __name__ == "__main__":
    unittest.main()
