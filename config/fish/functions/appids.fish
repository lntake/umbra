function appids --description 'Search installed desktop application IDs'
    python -c '
import os
import sys
import configparser
from pathlib import Path

query = " ".join(sys.argv[1:]).lower()

dirs = [
    Path(os.getenv("XDG_DATA_HOME") or Path.home()/".local/share"),
    *[Path(x) for x in os.getenv(
        "XDG_DATA_DIRS",
        "/usr/local/share:/usr/share"
    ).split(":") if x]
]

seen = set()
results = []

for directory in dirs:
    root = directory / "applications"
    if not root.exists():
        continue

    for entry in root.rglob("*.desktop"):
        appid = str(entry.relative_to(root))[:-8].replace("/", "-")

        if appid in seen:
            continue
        seen.add(appid)

        try:
            config = configparser.ConfigParser(
                interpolation=None, strict=False
            )
            config.read(entry, encoding="utf-8")
            section = config["Desktop Entry"]

            if section.get("Type") != "Application":
                continue

            if section.getboolean("Hidden", fallback=False):
                continue

            name = section.get("Name", "")
            icon = section.get("Icon", "")
            wmclass = section.get("StartupWMClass", "")

            if query not in " ".join(
                [name, appid, icon, wmclass]
            ).lower():
                continue

            results.append((name, appid, icon, wmclass))

        except (OSError, ValueError, KeyError, configparser.Error):
            continue

print("{:<32} {:<44} {}".format("APPLICATION", "DESKTOP ID", "ICON"))
print("-" * 100)

for name, appid, icon, wmclass in sorted(results, key=lambda x:x[0].lower()):
    print("{:<32} {:<44} {}".format(name, appid, icon))
    if query and wmclass:
        print("    StartupWMClass:", wmclass)

print("\nApplications found:", len(results))
' $argv
end
