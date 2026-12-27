"""Native capture binding regression checks."""
from pathlib import Path
import tomllib

root = Path(__file__).resolve().parents[1]
keys = tomllib.loads((root / "umbriel/bindings.toml").read_text())["keybinds"]
expected = {'Mod+Shift+S': 'screenshot-region --annotate', 'Alt+Shift+S': 'screenshot-annotate', 'Mod+Alt+P': 'color-pick', 'Mod+Ctrl+S': 'screenshot-fullscreen all --no-annotate --copy-to-clipboard --no-save-to-file --no-pipe-to-command'}
for chord, cmd in expected.items():
    assert keys[chord] == dict(action="spawn noctalia msg " + cmd, repeat=False), chord
assert "ocr" in str(keys["Mod+Ctrl+Alt+P"])
for name in ("desktop.py", "umbriel/bindings.toml", "umbriel/config.toml"):
    assert "omasnap" not in (root / name).read_text().lower(), name
print("Native capture and OCR bindings verified (no live capture or OCR performed)")
