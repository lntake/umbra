"""Umbriel shortcuts for Obsidian and local Swedish/English OCR."""
import json
import os
import subprocess as sp
import sys

def obsidian():
    data = json.loads(sp.check_output(["umbriel", "windows", "--json"]))
    if isinstance(data, dict):
        data = data.get("windows", [])
    for w in data:
        if str(w.get("app_id") or w.get("class")).lower() in ("obsidian", "md.obsidian.obsidian"):
            sp.run(["umbriel", "msg", "window-focus", str(w["id"])], check=True)
            return
    os.execlp("obsidian", "obsidian")

def ocr():
    selection = sp.run(["slurp"], capture_output=True, text=True)
    region = selection.stdout.strip()
    if selection.returncode or not region:
        return
    image = sp.check_output(["grim", "-g", region, "-"])
    result = sp.check_output(["tesseract", "stdin", "stdout", "-l", "swe+eng"], input=image)
    if result.strip():
        sp.run(["wl-copy"], input=result.rstrip(), check=True)

if __name__ == "__main__":
    {"obsidian": obsidian, "ocr": ocr}[sys.argv[1]]()
