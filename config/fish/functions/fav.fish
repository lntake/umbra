function fav --description 'Toggle current Orbit wallpaper favourite'
    python -c '
import json
import subprocess
import shutil
import sys
import os
from pathlib import Path

home = Path.home()
directory = Path(os.environ.get("UMBRA_ORBIT_DIR") or home / ".local/libexec/umbra-legacy-orbit")
if not directory.is_dir():
    sys.exit("Activate legacy Orbit or set UMBRA_ORBIT_DIR to the checkout orbit directory")
favorites = directory / "favorites.txt"
ctl = home / ".local/bin/orbit-wallpaper-control"

status = json.loads(subprocess.check_output(
    [ctl, "status", "--json"], text=True
))

current = status["shader"]["active"]

if not current:
    sys.exit("No active shader detected")

entries = favorites.read_text().splitlines() if favorites.exists() else []
entries = [x.strip() for x in entries if x.strip()]

if len(sys.argv) > 1:
    if sys.argv[1] != "list":
        sys.exit("Usage: fav [list]")
    print("Wallpaper favourites")
    for item in entries:
        marker = "▶" if item == current else "★"
        print(f"  {marker} {item}")
    print(f"\nTotal: {len(entries)}")
    sys.exit(0)

if current in entries:
    entries = [x for x in entries if x != current]
    message = f"Removed from favourites: {current}"
else:
    entries.append(current)
    message = f"Added to favourites: {current}"

temporary = favorites.with_suffix(".tmp")
temporary.write_text("".join(x + "\n" for x in entries))
os.replace(temporary, favorites)

print(message)
print(f"Total favourites: {len(entries)}")

if shutil.which("notify-send"):
    subprocess.run([
        "notify-send", "-a", "Umbra",
        "-i", "starred", "-t", "2500",
        "Wallpaper favourites", message
    ])
' $argv
end
