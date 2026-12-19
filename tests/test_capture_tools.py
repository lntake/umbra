import os, runpy, subprocess, tempfile, tomllib, unittest
from unittest.mock import patch
from pathlib import Path

class Tools(unittest.TestCase):
    def setUp(self):
        old = Path.cwd()
        self.addCleanup(os.chdir,old)
        self.d = runpy.run_path(str(Path(__file__).resolve().parents[1]/"desktop.py"))
        self.g = self.d["capture_text"].__globals__
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        self.g.update(cfg=home/"config", state=home/"state")
        self.live = home/"config"/self.d["BINDINGS"]
        self.live.parent.mkdir(parents=True)
        self.native = Path(self.d["BINDINGS"]).read_text()
        self.live.write_text(self.native)
        self.oma = self.d["capture_text"](self.native, "omasnap")

    def test_roundtrip(self):
        self.assertIn("omasnap-umbriel.py", self.oma)
        self.assertEqual(tomllib.loads(self.d["capture_text"](self.oma,"native")),tomllib.loads(self.native))
        self.assertEqual(self.oma,self.d["capture_text"](self.oma,"omasnap"))

    def test_legacy_live(self):
        old = { "Mod+Alt+P": 'spawn pkill -x -u "$(id -u)" hyprpicker || hyprpicker -a',
                "Mod+Shift+S": 'spawn "$HOME/Projects/umbra/scripts/omasnap/omasnap-umbriel.py"',
                "Alt+Shift+S": 'spawn "$HOME/Projects/umbra/scripts/omasnap/omasnap-umbriel.py" --editor overlay'}
        import json
        text = "[keybinds]\n" + "".join(f'"{k}" = {json.dumps(v)}\n' for k,v in old.items())
        text += '"Mod+Ctrl+S" = "spawn grim -"\n"Mod+Ctrl+Alt+P" = "spawn myocr"\n'
        new = tomllib.loads(self.d["capture_text"](text,"omasnap"))["keybinds"]
        self.assertIn("color-pick",new["Mod+Alt+P"])
        self.assertIn("--editor overlay",new["Alt+Shift+S"])
        self.assertEqual(new["Mod+Ctrl+S"],"spawn grim -")
        self.assertEqual(new["Mod+Ctrl+Alt+P"],"spawn myocr")

    def test_prompt(self):
        self.g["oma_available"] = lambda: True
        with patch("sys.stdin.isatty",return_value=True), patch("builtins.input",side_effect=["","y","","n"]):
            select = self.d["choose_capture"]
            self.assertEqual(select(None,self.live),"native")
            self.assertEqual(select(None,self.live),"omasnap")
            self.live.write_text(self.oma)
            self.assertEqual(select(None,self.live),"omasnap")
            self.assertEqual(select(None,self.live),"native")

    def test_missing(self):
        self.g["oma_available"] = lambda: False
        self.assertEqual(self.d["choose_capture"]("omasnap",self.live),"native")

    def test_staged(self):
        def inspect(source):
            self.assertEqual((source/self.d["BINDINGS"]).read_text(),self.oma)
        self.d["with_layout"](inspect,None,"omasnap")
        self.assertEqual(Path(self.d["BINDINGS"]).read_text(),self.native)

    def test_rollback(self):
        self.g["oma_available"] = lambda: True
        with patch("os.getuid",return_value=1000), patch.dict(self.g,run=unittest.mock.Mock(side_effect=["ok", RuntimeError()])):
            self.assertRaises(RuntimeError,self.d["capture_only"],"omasnap")
        self.assertEqual(self.live.read_text(),self.native)

    def test_custom(self):
        self.assertRaises(SystemExit,self.d["capture_text"],self.native.replace("noctalia msg color-pick","custom"),"omasnap")

    def test_missing_binary_at_runtime(self):
        self.g["ADAPTER"] = Path("/missing adapter/omasnap-umbriel.py")
        data = tomllib.loads(self.d["capture_text"](self.native,"omasnap"))
        command = data["keybinds"]["Mod+Shift+S"].removeprefix("spawn ")
        out = subprocess.check_output(["sh","-c",'noctalia() { echo "$@"; }; '+command],text=True)
        self.assertEqual(out.strip(),"msg screenshot-region")

if __name__ == "__main__":
    unittest.main()
