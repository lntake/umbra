"""Inspect Linux hardware and optionally create a private TOML inventory."""
import argparse
import math
import os
import subprocess
import tempfile
from decimal import Decimal
import json
from pathlib import Path
import re
import tomllib


def read(path):
    try:
        return path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        return ""


def children(path):
    try:
        return sorted(path.iterdir())
    except OSError:
        return []


def capture(root=Path("/")):
    sysclass = root / "sys/class"
    chassis = read(sysclass / "dmi/id/chassis_type")
    kind = "unknown"
    if chassis in {"8", "9", "10", "14", "31", "32"}:
        kind = "laptop"
    elif chassis in {"3", "4", "5", "6", "7", "13", "15", "35", "36"}:
        kind = "desktop"
    data = {"snapshot_version": 1, "chassis_hint": kind}
    osinfo = read(root / "etc/os-release") or read(root / "usr/lib/os-release")
    distro = re.search(r"""^ID=["']?([a-z0-9._-]+)["']?$""", osinfo, re.M)
    if distro:
        data["distribution"] = distro[1]
    cpu = re.search(r"^model name[ \t]*:[ \t]*(.+)$", read(root / "proc/cpuinfo"), re.M)
    if cpu:
        data["cpu_model"] = " ".join(cpu[1].split())
    ram = re.search(r"^MemTotal:\s+(\d+) kB$", read(root / "proc/meminfo"), re.M)
    if ram:
        data["usable_ram_mib"] = int(ram[1]) // 1024

    supplies = [p for p in children(sysclass / "power_supply")
                if read(p / "scope") != "Device"]
    data["battery_entries"] = sum(read(p / "type") == "Battery" for p in supplies)
    data["mains_entries"] = sum(read(p / "type") == "Mains" for p in supplies)

    cards, outputs = [], []
    for path in children(sysclass / "drm"):
        if re.fullmatch(r"card[0-9]+", path.name):
            device = path / "device"
            card = {"card": path.name}
            for key in ("vendor", "device"):
                value = read(device / key)
                if re.fullmatch(r"0x[0-9a-fA-F]{4}", value):
                    card[key + "_id"] = value
            try:
                driver = (device / "driver").readlink().name
                if re.fullmatch(r"[a-zA-Z0-9_.-]+", driver):
                    card["driver"] = driver
            except OSError:
                pass
            size = read(device / "mem_info_vram_total")
            if size.isdecimal():
                card["reported_vram_mib"] = int(size) // 1048576
            cards.append(card)
        match = re.fullmatch(r"(card[0-9]+)-([A-Za-z0-9-]+)", path.name)
        if match and read(path / "status") == "connected":
            modes = read(path / "modes").splitlines()
            outputs.append(dict(card=match[1], connector=match[2],
                                internal_hint=match[2].startswith(("eDP-", "LVDS-", "DSI-")),
                                advertised_sizes=list(dict.fromkeys(
                                    m for m in modes if re.fullmatch(r"\d+x\d+", m)))[:5]))
    data.update(drm_cards=cards, connected_outputs=outputs)
    return data


def render(data):
    lines = []
    for key, value in data.items():
        if isinstance(value, list) and value:
            continue
        lines.append(f"{key} = {json.dumps(value, ensure_ascii=False)}")
    for key in ("drm_cards", "connected_outputs", "active_outputs"):
        for entry in data.get(key, []):
            lines.append(f"\n[[{key}]]")
            lines.extend(f"{k} = {json.dumps(v, ensure_ascii=False)}" for k, v in entry.items())
    result = "\n".join(lines)
    if tomllib.loads(result) != data:
        raise ValueError("Snapshot failed TOML verification")
    return result


def parse_outputs(text):
    """Keep only monitor geometry from Umbriel's JSON response."""
    result = []
    seen = set()
    try:
        for output in json.loads(text):
            name = output["name"]
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9-]*-\d+", name) or name in seen:
                raise ValueError
            seen.add(name)
            if output["enabled"] is False:
                continue
            mode, = (m for m in output["modes"] if m["current"] is True)
            w, h, mhz = mode["width"], mode["height"], mode["refresh_mhz"]
            x, y = output["position"]["x"], output["position"]["y"]
            scale, transform = output["scale"], output["transform"]
            if (output["enabled"] is not True or any(type(i) is not int for i in (w,h,mhz,x,y))
                    or min(w,h,mhz) <= 0 or type(scale) not in (int,float)
                    or not math.isfinite(scale) or scale <= 0 or not re.fullmatch("[a-z0-9-]+", transform)):
                raise ValueError
            result.append(dict(connector=name, mode=f"{w}x{h}@{mhz/1000:.3f}",
                               position=[x,y], scale=scale, transform=transform))
    except (KeyError, TypeError, ValueError, OverflowError):
        raise ValueError("Invalid or ambiguous Umbriel output data") from None
    if not result:
        raise ValueError("No enabled Umbriel outputs found")
    return sorted(result, key=lambda row: row["connector"])


def check_layout(rows, profile):
    expected = profile.get("output")
    if not isinstance(expected, dict) or set(expected) != {r["connector"] for r in rows}:
        raise ValueError("Active connectors differ from the profile")
    for row in rows:
        name = row["connector"]
        entry = expected[name]
        if not isinstance(entry, dict):
            raise ValueError("Invalid monitor entry")
        mode = re.fullmatch(r"(\d+x\d+)@(\d+(?:\.\d+)?)", str(entry.get("mode")))
        size, hz = row["mode"].split("@")
        if not mode or mode[1] != size or Decimal(mode[2]) != Decimal(hz):
            raise ValueError(f"{name} mode mismatch")
        for key, default in (("position", None), ("scale", 1.0), ("transform", "normal")):
            if row[key] != entry.get(key, default):
                raise ValueError(f"{name} {key} mismatch")


def save(directory, content):
    """Publish a complete file without replacing an existing path."""
    target = directory / "detected.toml"
    with tempfile.NamedTemporaryFile(dir=directory, mode="w", encoding="utf-8") as tmp:
        tmp.write(content + "\n")
        tmp.flush()
        os.link(tmp.name, target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--umbriel", action="store_true", help="include live output geometry")
    parser.add_argument("--check-monitors", type=Path, help="compare live layout with monitor TOML")
    parser.add_argument("--save-to", type=Path, help="create detected.toml in an existing directory")
    args = parser.parse_args()
    data = capture()
    try:
        if args.umbriel or args.check_monitors:
            raw = subprocess.check_output(["umbriel", "outputs", "--json"], timeout=5,
                                          stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
            rows = parse_outputs(raw)
            if args.check_monitors:
                with args.check_monitors.open("rb") as stream:
                    check_layout(rows, tomllib.load(stream))
            data.update(snapshot_version=2, active_outputs=rows)
        content = render(data)
        if args.save_to:
            save(args.save_to, content)
        print(content)
    except FileExistsError:
        parser.error("detected.toml already exists. No file replaced.")
    except (subprocess.SubprocessError, UnicodeError, tomllib.TOMLDecodeError):
        parser.error("Could not read Umbriel output or TOML. Check the session and profile.")
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
