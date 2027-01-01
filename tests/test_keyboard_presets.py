"""Check the four native profiles in isolation. Pass --native on Umbriel."""
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "umbriel"
BASE = ROOT / "portable"
NATIVE = "--native" in sys.argv
if NATIVE:
    sys.argv.remove("--native")


def load(path):
    return tomllib.loads(path.read_text())


def merge(*tables):
    aliases = {"super": "mod", "control": "ctrl", "mod4": "mod", "mod1": "alt"}
    seen = set()
    result = {}
    for table in tables:
        for key, action in table.items():
            chord = frozenset(aliases.get(k, k) for k in key.lower().split("+"))
            if chord in seen:
                raise ValueError(f"Conflicting shortcut {key}")
            seen.add(chord)
            result[key] = action
    return result


class Presets(unittest.TestCase):
    def test_route_parity(self):
        import runpy
        from itertools import product
        layout_keys = runpy.run_path(str(ROOT.parent/'guided.py'))['layout_bindings']
        wheel = runpy.run_path(str(ROOT.parent/'session_theme.py'))['wheel']
        expected = {
            'Mod+WheelUp': 'window-focus-left', 'Mod+WheelDown': 'window-focus-right',
            'Mod+Shift+WheelUp': 'workspace-previous', 'Mod+Shift+WheelDown': 'workspace-next',
            'Mod+Ctrl+WheelUp': 'zoom-in', 'Mod+Ctrl+WheelDown': 'zoom-out',
        }
        for preset, layout in product(('standard','personal'), ('us','se')):
            with self.subTest(preset=preset, layout=layout):
                raw = (BASE/f'bindings/{preset}.toml').read_text()
                fresh = layout_keys(raw, preset, layout)
                main = (BASE/'config.toml').read_text()
                private, config = wheel(fresh, main)
                def bindings(text, config):
                    return merge(tomllib.loads(text)['keybinds'],
                                 tomllib.loads(config).get('keybinds', {}))
                keys = bindings(fresh, main)
                self.assertEqual(keys, bindings(private.decode(), config.decode()))
                self.assertEqual({k:v for k,v in keys.items() if 'wheel' in k.lower()}, expected)

    def test_conflict(self):
        with self.assertRaises(ValueError):
            merge({"Mod+Alt+Left": "a"}, {"Alt+Super+LEFT": "b"})

    def test_personal(self):
        legacy = merge(*(load(ROOT / name)["keybinds"]
                         for name in ("config.toml", "bindings.toml")))
        personal = load(BASE / "bindings/personal.toml")["keybinds"]
        standard = load(BASE / "bindings/standard.toml")["keybinds"]
        for keys in (standard, personal):
            for key in ("Mod", "Mod+Q", "Mod+P", "Mod+Shift+A", "Mod+Shift+O",
                        "Mod+Shift+N", "Mod+Shift+Q", "Mod+Alt+Return", "Mod+Ctrl+Escape"):
                self.assertNotIn(key, keys)
            for cmd in ("spawn kate", "spawn kcalc", "obsidian", "chatgpt.com",
                        " tmux", " btop", "session-quit", "column-focus-tab "):
                self.assertNotIn(cmd, str(keys))
            self.assertEqual(keys["Mod+Shift+B"], keys["Mod+Shift+Return"])
            self.assertEqual(keys["Mod+Ctrl+Tab"], "workspace-focus-last")
            for key in ("Alt+Tab", "Alt+Shift+Tab", "Print", "Mod+Shift+0",
                        "Mod+R", "Mod+Shift+R", "Mod+Ctrl+WheelUp", "Mod+Ctrl+WheelDown"):
                self.assertEqual(keys[key], (standard if "Wheel" in key or key.endswith("+R") else legacy)[key])
            for direction in ("Left", "Right", "Up", "Down"):
                for modifier in ("Ctrl", "Alt"):
                    key = f"Mod+Shift+{modifier}+{direction}"
                    self.assertEqual(keys[key], legacy[key])
        self.assertEqual(standard["Mod+0"], personal["Mod+Alt+0"])
        self.assertEqual(standard["Mod+Alt+L"], personal["Mod+L"])
        for prefix, axis in (("Mod+", "primary"), ("Mod+Ctrl+", "secondary")):
            for key, sign in (("plus", "+"), ("0", "-")):
                self.assertEqual(personal[prefix + key], f"window-modify-{axis}-extent {sign}0.05")
        media = {"XF86Audio" + name for name in
                 ("RaiseVolume", "LowerVolume", "Mute", "Play", "Next", "Prev")}
        for key in media:
            self.assertEqual(standard[key], personal[key])
            self.assertTrue(personal[key]["allow_when_locked"])
        for key in (legacy.keys() & personal.keys()) - media - {"Mod+0", "Mod+WheelUp", "Mod+WheelDown"}:
            self.assertEqual(legacy[key], personal[key])

    def test_personal_shortcuts(self):
        keys = load(BASE / "bindings/personal.toml")["keybinds"]
        self.assertEqual(keys["Mod+Space"], "spawn noctalia msg panel-toggle launcher")
        self.assertEqual(keys["Mod+E"].split(" #")[0], "spawn luciole")
        self.assertEqual(keys["Mod+W"], "window-close")
        self.assertEqual(keys["Mod+Shift+B"], keys["Mod+Shift+Return"])
        self.assertNotIn("Mod+B", keys)

    def test_orbit(self):
        actions = load(BASE / "bindings/orbit.toml")["keybinds"]
        expected = {"Mod+Alt+Left": "prev", "Mod+Alt+Right": "next",
                    "Mod+Alt+W": "random", "Mod+Ctrl+W": "settings",
                    "Mod+Alt+A": "animation toggle", "Mod+Ctrl+Alt+A": "fps cycle"}
        self.assertEqual(actions.keys(), expected.keys())
        for key, arg in expected.items():
            cmd = ('spawn "$HOME/.local/bin/orbit-wallpaper-settings"' if arg == "settings"
                   else 'spawn python3 -IB "$HOME/.local/libexec/umbra-orbit/portal.py" ' + arg)
            self.assertTrue(actions[key]["action"].startswith(cmd + " # Orbit "))
            self.assertIs(actions[key]["repeat"], False)

    def test_profiles(self):
        template = (BASE / "config.toml").read_text()
        default = tomllib.loads(template)
        self.assertEqual(default["include"], {"files": ["bindings/standard.toml"],
                                             "optional": {"files": ["bindings/orbit.toml", "outputs.toml", "noctalia.toml"]}})
        self.assertEqual(default["layout"]["mode"], "dwindle")
        self.assertEqual(default["general"]["autostart"], ["noctalia"])
        self.assertNotIn("keybinds", default)
        self.assertEqual(default["input"]["focus"]["follows_mouse"], "sloppy")
        self.assertIs(default["input"]["cursor"]["follows_focus"], True)
        for preset in ("standard", "personal"):
            for orbit in (False, True):
                with self.subTest(preset=preset, orbit=orbit), tempfile.TemporaryDirectory() as tmp:
                    d = Path(tmp)
                    (d / "bindings").mkdir()
                    text = template.replace("standard.toml", preset + ".toml")
                    if not orbit:
                        text = text.replace('"bindings/orbit.toml", ', '')
                    config = d / "config.toml"
                    config.write_text(text)
                    inc = load(config)["include"]
                    names = inc["files"] + inc["optional"]["files"]
                    tables = []
                    for name in names:
                        if name in ("noctalia.toml", "outputs.toml"):
                            continue
                        dest = d / name
                        dest.write_bytes((BASE / name).read_bytes())
                        tables.append(load(dest)["keybinds"])
                    keys = merge(*tables)
                    self.assertEqual(len(keys), (104 if preset == "standard" else 107) + 6 * orbit)
                    self.assertEqual(keys["Mod+Ctrl+Left"], "column-focus-tab-previous")
                    self.assertEqual(keys["Mod+Ctrl+Right"], "column-focus-tab-next")
                    self.assertEqual(keys["Mod+Shift+K"], "cheatsheet-toggle")
                    for key in ("XF86MonBrightnessUp", "XF86MonBrightnessDown", "XF86AudioMicMute"):
                        self.assertIn(key, keys)
                    self.assertNotIn("soul/", str(keys))
                    if not orbit:
                        self.assertNotIn("orbit", str(keys).lower())
                    if NATIVE:
                        subprocess.run(["umbriel", "config", "validate", "-c", config], check=True)


if __name__ == "__main__":
    unittest.main()
