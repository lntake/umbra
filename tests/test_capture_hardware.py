from pathlib import Path
import runpy
import json
import tempfile
import tomllib
import unittest

module = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/capture_hardware.py"))


class CaptureTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def put(self, name, value):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value)

    def snapshot(self):
        return tomllib.loads(module["render"](module["capture"](self.root)))

    def test_missing(self):
        data = self.snapshot()
        self.assertEqual(data["chassis_hint"], "unknown")
        self.assertEqual(data["drm_cards"], [])
        self.assertNotIn("usable_ram_mib", data)

    def test_laptop(self):
        self.put("sys/class/dmi/id/chassis_type", "10")
        self.put("sys/class/power_supply/BAT0/type", "Battery")
        self.put("sys/class/power_supply/mouse/type", "Battery")
        self.put("sys/class/power_supply/mouse/scope", "Device")
        self.put("sys/class/drm/card1-eDP-1/status", "connected")
        self.put("sys/class/drm/card1-DP-1/status", "disconnected")
        data = self.snapshot()
        self.assertEqual(data["chassis_hint"], "laptop")
        self.assertEqual(data["battery_entries"], 1)
        self.assertEqual(len(data["connected_outputs"]), 1)
        self.assertTrue(data["connected_outputs"][0]["internal_hint"])

    def test_desktop(self):
        self.put("etc/os-release", 'ID="arch"')
        self.put("sys/class/dmi/id/chassis_type", "3")
        self.put("proc/cpuinfo", 'model name : Test "CPU"\nSerial : PRIVATE')
        self.put("proc/meminfo", "MemTotal: 1048576 kB")
        self.put("sys/class/drm/card0/device/vendor", "0x8086")
        self.put("sys/class/drm/card1/device/mem_info_vram_total", str(16 << 30))
        (self.root / "sys/class/drm/card1/device/driver").symlink_to("../../amdgpu")
        self.put("sys/class/drm/card1-DP-1/status", "connected")
        self.put("sys/class/drm/card1-DP-1/modes", "1920x1080\n1920x1080\nPRIVATE")
        self.put("sys/class/dmi/id/product_serial", "PRIVATE")
        data = self.snapshot()
        self.assertNotIn("PRIVATE", str(data))
        self.assertEqual(data["distribution"], "arch")
        self.assertEqual(data["chassis_hint"], "desktop")
        self.assertEqual(data["usable_ram_mib"], 1024)
        self.assertEqual(data["drm_cards"][1]["driver"], "amdgpu")
        self.assertEqual(data["drm_cards"][1]["reported_vram_mib"], 16384)
        self.assertEqual(data["connected_outputs"][0]["advertised_sizes"], ["1920x1080"])


class DisplayTests(unittest.TestCase):
    sample = json.dumps([
        dict(name="eDP-1", enabled=True, serial="PRIVATE", description="PRIVATE",
             position=dict(x=-1920,y=0), scale=1.25, transform="normal",
             modes=[dict(width=1920,height=1080,refresh_mhz=60000,current=False,preferred=True),
                    dict(width=1920,height=1080,refresh_mhz=120000,current=True,preferred=False)]),
        dict(name="DP-1", enabled=False)])

    def test_current(self):
        rows = module["parse_outputs"](self.sample)
        self.assertEqual(len(rows), 1)
        self.assertNotIn("PRIVATE", str(rows))
        entry = dict(position=[-1920, 0], scale=1.25, mode="1920x1080@120.0")
        profile = {"output": {"eDP-1": entry}}
        module["check_layout"](rows, profile)
        entry["scale"] = 1
        with self.assertRaises(ValueError):
            module["check_layout"](rows, profile)

    def test_both_flags(self):
        sample = json.loads(self.sample)
        mode = sample[0]["modes"][1]
        mode.update(preferred=True, refresh_mhz=59940)
        self.assertEqual(module["parse_outputs"](json.dumps(sample))[0]["mode"], "1920x1080@59.940")

    def test_invalid(self):
        sample = json.loads(self.sample)
        row = sample[0]
        for data in ([], sample * 2, [row | dict(modes=[])], [row | dict(modes=row["modes"]*2)],
                     [row | dict(scale=0)], [row | dict(position={"x":"PRIVATE","y":0})]):
            with self.assertRaises(ValueError):
                module["parse_outputs"](json.dumps(data))
        with self.assertRaises(ValueError):
            module["parse_outputs"]("")

    def test_exclusive(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            module["save"](path, "a = 1")
            with self.assertRaises(FileExistsError):
                module["save"](path, "a = 2")
            self.assertEqual((path / "detected.toml").read_text(), "a = 1\n")
            self.assertEqual((path / "detected.toml").stat().st_mode & 0o077, 0)


if __name__ == "__main__":
    unittest.main()
