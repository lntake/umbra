import argparse, hashlib
import os, sys, json, shutil, tempfile, subprocess as sp, tomllib, re
from pathlib import Path
root = Path(__file__).resolve().parent
invocation_dir = Path.cwd()
os.chdir(root)
cfg = Path(os.getenv("XDG_CONFIG_HOME") or Path.home()/".config")
state = Path(os.getenv("XDG_STATE_HOME") or Path.home()/".local/state")/"umbra-backups"
terminal_file = "alacritty/alacritty.toml"
prompt_file = "alacritty/starship.toml"
kitty_file = "kitty/kitty.conf"
layout_file = "umbriel/outputs.toml"
main_file = "umbriel/config.toml"
presets = ("standard", "personal")
binding_files = {f"umbriel/bindings/{name}.toml" for name in (*presets, "orbit")}
base_files = [layout_file, "umbriel/personal.py", "umbriel/bindings.toml", "umbriel/config.toml"]
fragments = sorted(x.relative_to(root).as_posix() for x in (root/"noctalia").glob("*.toml"))
files = [layout_file, *fragments, *base_files[1:]]
def run(*a, **kw):
    return sp.check_output(a,text=True,**kw)
def require(cond,msg):
    if not cond: raise SystemExit(msg)
def render(outputs):
    active = [o for o in outputs if o["connected"] and o["enabled"]]
    require(active,"No active displays")
    lines = []
    for o in active:
        n = o["name"]
        require(re.fullmatch(r'[a-zA-Z0-9_-]+',n) and o.get("rotation",1)==1 and not o.get("replicationSource"),"Unsupported display name, rotation or mirroring")
        m = next(m for m in o["modes"] if str(m["id"])==str(o["currentModeId"]))
        s,p = m["size"],o["pos"]
        hz = round(float(m["refreshRate"]),3)
        lines.extend([f'[output."{n}"]',f'mode = "{s["width"]}x{s["height"]}@{hz}"',
                      f'position = [{p["x"]}, {p["y"]}]',f'scale = {float(o["scale"])}',
                      'workspaces = 10','cyclic_workspaces = true',''])
        if o.get('priority')==1:
            lines.insert(0,f'[general]\nxwayland_primary_output = "{n}"\n')
            lines.insert(-1,'focus_at_startup = true')
    data = '\n'.join(lines)
    tomllib.loads(data)
    return data
def copy(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    require(not dst.is_symlink() and (not dst.exists() or dst.is_file()),f"Check {dst}")
    with tempfile.NamedTemporaryFile(dir=dst.parent,delete=False) as t:
        try:
            t.write(src.read_bytes())
            t.flush()
            os.fsync(t.fileno())
            os.replace(t.name, dst)
        finally:
            Path(t.name).unlink(missing_ok=True)
def validate(source=None):
    source = source or root
    for f in files:
        if f.endswith(".toml"): tomllib.loads((source/f).read_text())
        else: compile((source/f).read_text(), f, "exec")
    if source != root or tomllib.loads((source/layout_file).read_text()):
        check_layout(source/layout_file)
    native_validate(source)

def check_layout(path):
    layout = tomllib.loads(path.read_text())
    outputs = layout.get("output")
    require(isinstance(outputs, dict) and outputs and all(isinstance(v, dict) for v in outputs.values()),
            "Expected an [output] table with at least one connector")
    general = layout.get("general", {})
    require(layout.keys() <= {"general", "output"} and isinstance(general, dict)
            and general.keys() <= {"xwayland_primary_output"},
            "Monitor profiles may only set outputs and general.xwayland_primary_output")
    primary = general.get("xwayland_primary_output")
    require(primary is None or (isinstance(primary, str) and primary in outputs),
            "Primary output must reference a configured connector")

def native_validate(source):
    print(run('umbriel','config','validate',env=dict(os.environ,XDG_CONFIG_HOME=str(source))))

def with_layout(action, path):
    if path is None:
        return action()
    require(path.is_file() and not path.is_symlink(), "Expected a regular monitor profile")
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory)
        for f in files:
            require((root/f).is_file() and not (root/f).is_symlink() and not (root/f).parent.is_symlink(), f"Review source {f}")
            copy(path if f == layout_file else root/f, source/f)
        return action(source)

def safe_destination(f):
    path = Path(f)
    require(f in (terminal_file, prompt_file, kitty_file) or f in base_files or f in binding_files or (path.parent == Path("noctalia") and path.suffix == ".toml"
            and str(path) == f), f"Invalid backup path {f}")
    dest = cfg/path
    for parent in path.parents:
        require(not (cfg/parent).is_symlink(), f"Review directory {cfg/parent}")
    require(not dest.exists() or dest.is_file(), f"Review {dest}")
    return dest

def deploy(source=None):
    require(os.getuid()!=0, "Run as your desktop user")
    require(not run("git","status","--porcelain").strip(), "Commit changes first")
    require("noctalia/94-polkit.toml" in files, "Missing polkit configuration")
    for f in files:
        run("git","--literal-pathspecs","ls-files","--error-unmatch","--",f)
        require(Path(f).is_file() and not Path(f).is_symlink()
                and not Path(f).parent.is_symlink(), f"Review source {f}")
    if source is None:
        validate()
    else:
        validate(source)
    if source is None and not tomllib.loads((root/layout_file).read_text()):
        # Keep a host layout across a legacy update. Validate it with the new files.
        current = safe_destination(layout_file)
        if current.exists() or current.is_symlink():
            require(current.is_file() and not current.is_symlink(), f"Review {current}")
            if tomllib.loads(current.read_text()):
                with_layout(validate, current)
            return install(root, [f for f in files if f != layout_file])
    install(source or root, files)

def portable(action, profile, preset, guided=None):
    """Stage only public, portable inputs. Existing includes stay user-owned."""
    if action == "deploy":
        require(os.getuid()!=0, "Run as your desktop user")
        require(not run("git","status","--porcelain").strip(), "Commit changes first")
    require("noctalia/94-polkit.toml" in fragments, "Missing polkit configuration")

    def checkout(name):
        path = root/name
        require(path.is_file() and not path.is_symlink() and
                all(not (root/d).is_symlink() for d in Path(name).parents),
                f"Review source {name}")
        if action == "deploy":
            run("git","--literal-pathspecs","ls-files","--error-unmatch","--",name)
        return path

    template = checkout("umbriel/portable/config.toml").read_text()
    require(template.count("bindings/standard.toml") == 1, "Review portable template")
    configs = {k: template.replace("bindings/standard.toml", f"bindings/{k}.toml")
               for k in presets}
    if action == "deploy":
        current = safe_destination(main_file)
        require(not current.is_symlink(), f"Review {current}")
        if current.exists() and guided is None:
            previous = next((k for k, v in configs.items() if current.read_bytes() == v.encode()), None)
            require(previous, f"Preserve customized {current}. Review migration separately.")
            preset = preset or previous
    preset = preset or "standard"
    print("Portable preset:", preset)
    with tempfile.TemporaryDirectory() as directory:
        stage = Path(directory)
        selected = {}
        if profile is not None:
            require(profile.is_file() and not profile.is_symlink(), "Expected a regular monitor profile")
            selected[layout_file] = profile
        for f in fragments:
            selected[f] = checkout(f)
        if preset == "personal":
            selected["umbriel/personal.py"] = checkout("umbriel/personal.py")
        if guided:
            def available(name, *alternatives):
                paths = (cfg/name, *alternatives)
                return action == "validate" or not (
                    (cfg/name).parent.is_symlink() or
                    any(p.exists() or p.is_symlink() for p in paths))
            if available(kitty_file):
                selected[kitty_file] = checkout(kitty_file)
            if preset == "personal" and available(terminal_file, cfg/"alacritty.toml",
                    Path.home()/".alacritty.toml", Path.home()/".config"/terminal_file,
                    Path.home()/".config/alacritty.toml"):
                if guided.startswith("minimal:"):
                    selected[terminal_file] = checkout("alacritty/minimal.toml")
                else:
                    if available(prompt_file):
                        selected[prompt_file] = checkout(prompt_file)
                    selected[terminal_file] = checkout(terminal_file)
        for key in (preset, "orbit"):
            selected[f"umbriel/bindings/{key}.toml"] = checkout(f"umbriel/portable/bindings/{key}.toml")
        for f, path in selected.items():
            copy(path, stage/f)
            data = (stage/f).read_text()
            if f.endswith(".toml"):
                tomllib.loads(data)
            elif f.endswith(".py"):
                compile(data, f, "exec")
        if profile is not None:
            check_layout(stage/layout_file)
        (stage/main_file).write_text(configs[preset])
        if action == "deploy":
            for name in ("outputs.toml", "noctalia.toml"):
                f = "umbriel/" + name
                if f in selected:
                    continue
                path = cfg/f
                require(not path.is_symlink(), f"Review {path}")
                if path.exists():
                    require(path.is_file(), f"Review {path}")
                    copy(path, stage/f)
        if guided is not None:
            import runpy
            runpy.run_path(str(checkout("guided.py")))["configure"](stage, selected, preset, guided)
            if action == "deploy" and current.exists():
                require(current.read_bytes() == (stage/main_file).read_bytes(),
                        f"Preserve customized {current}. Review migration separately.")
            sp.run(["noctalia", "config", "validate", stage/"noctalia"], check=True)
        native_validate(stage)
        if action == "deploy":
            install(stage, [*selected, main_file], portable_mode=True)

def check_backup_state():
    require(not state.is_symlink(), "Review backup directory link")
    if state.exists():
        info = state.stat()
        require(state.is_dir() and info.st_uid == os.getuid() and not info.st_mode & 0o022,
                "Backup directory must be owned by you and not writable by others")
    latest = state/"latest"
    require(not latest.is_symlink() and (not latest.exists() or latest.is_file()),
            "Invalid backup pointer")

def install(source, names, portable_mode=False):
    managed = {}
    for f in names:
        dest = safe_destination(f)
        if dest.is_symlink():
            require(f in fragments and dest.resolve() == root/f, f"Review symlink {dest}")
            print("Keeping existing link", dest)
            continue
        require(dest.resolve() != root/f, "Configuration points at checkout")
        if portable_mode and dest.exists():
            if dest.read_bytes() == (source/f).read_bytes():
                continue
            require(f in (main_file, layout_file), f"Preserve customized {dest}. Review migration separately.")
        managed[f] = dest.exists()
    if not managed:
        print("Unchanged. No backup needed.")
        return
    check_backup_state()
    state.mkdir(mode=0o700,parents=True,exist_ok=True)
    backup = Path(tempfile.mkdtemp(dir=state))
    for f, exists in managed.items():
        if exists:
            copy(cfg/f, backup/f)
    originals = {f: hashlib.sha256((backup/f).read_bytes()).hexdigest()
                 for f, exists in managed.items() if exists}
    (backup/"originals.json").write_text(json.dumps(originals))
    (backup/"manifest.json").write_text(json.dumps(managed, indent=2))
    # Distinguish later user edits from an interrupted installation.
    deployed = {f: hashlib.sha256((source/f).read_bytes()).hexdigest() for f in managed}
    (backup/"deployed.json").write_text(json.dumps(deployed))
    (backup/"commit").write_text(run("git","rev-parse","HEAD"))
    latest = state/"latest"
    previous = latest.read_bytes() if latest.is_file() else None
    pointer = backup/"pointer"
    pointer.write_text(backup.name)
    os.replace(pointer, state/"latest")
    print("Backup", backup)
    written = []
    try:
        for f in managed:
            copy(source/f, cfg/f)
            written.append(f)
        print(run("umbriel","config","validate"))
    except (Exception, SystemExit, KeyboardInterrupt):
        # Do not undo concurrently edited files or touch unwritten entries.
        for f in reversed(written):
            dest = safe_destination(f)
            require(not dest.is_symlink() and dest.read_bytes() == (source/f).read_bytes(),
                    f"Concurrent edit at {dest}. Review {backup}")
            if managed[f]:
                copy(backup/f, dest)
            else:
                dest.unlink()
        if latest.read_text() == backup.name:
            if previous is None:
                latest.unlink()
            else:
                pointer.write_bytes(previous)
                os.replace(pointer, latest)
        print("Reverted deployment writes", file=sys.stderr)
        raise

def rollback():
    check_backup_state()
    name = (state/"latest").read_text().strip()
    require(re.fullmatch(r"tmp[a-zA-Z0-9_-]+", name), "Invalid backup name")
    backup = state/name
    require(not backup.is_symlink() and (backup/"commit").is_file(), "No backup")
    manifest = backup/"manifest.json"
    hashes = backup/"deployed.json"
    originals = backup/"originals.json"
    for metadata in (manifest, hashes, originals):
        require(not metadata.is_symlink() and (not metadata.exists() or metadata.is_file()),
                f"Invalid backup metadata {metadata}")
    require(manifest.is_file() or not hashes.exists(), "Missing backup manifest")
    deployed = None
    if manifest.is_file():
        managed = json.loads(manifest.read_text())
        require(isinstance(managed, dict) and managed, "Invalid manifest")
        if hashes.is_file():
            deployed = json.loads(hashes.read_text())
            require(isinstance(deployed, dict) and deployed.keys() == managed.keys(), "Invalid deployed file list")
    else:
        # Legacy backups cannot distinguish absent files from unmanaged ones.
        print("Legacy backup. Restoring saved files only.")
        managed = {f: True for f in [*base_files, "noctalia/90-launcher.toml"]
                   if (backup/f).is_file()}
    expected = None
    if originals.is_file():
        expected = json.loads(originals.read_text())
        require(isinstance(expected, dict) and expected.keys() == {f for f in managed if managed[f]},
                "Invalid original file list")
    for f, exists in managed.items():
        dest = safe_destination(f)
        require(not dest.is_symlink() and dest.resolve() != root/f, f"Review {dest}")
        saved = backup/f
        require(type(exists) is bool and not saved.is_symlink()
                and all(not (backup/part).is_symlink() for part in Path(f).parents)
                and (saved.is_file() if exists else not saved.exists()),
                f"Invalid backup entry {f}")
        if exists and expected is not None:
            require(hashlib.sha256(saved.read_bytes()).hexdigest() == expected[f],
                    f"Backup contents changed for {f}. No files restored.")
        if dest.exists():
            content = dest.read_bytes()
            require((deployed is not None and hashlib.sha256(content).hexdigest() == deployed[f])
                    or (exists and content == saved.read_bytes()),
                    f"Preserve later edit at {dest}. Move it aside before retrying rollback.")
    for f, exists in managed.items():
        if exists:
            copy(backup/f, cfg/f)
        else:
            (cfg/f).unlink(missing_ok=True)
    print("Restored", backup)
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("validate", "deploy"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--monitors", type=Path, help="external monitor TOML")
        cmd.add_argument("--guided", help="fresh installer choices from install.sh")
        choice = cmd.add_mutually_exclusive_group()
        choice.add_argument("--preset", choices=presets)
        choice.add_argument("--legacy", action="store_true", help="workstation files, overwrites managed destinations")
    commands.add_parser("rollback")
    commands.add_parser("capture", help="legacy Plasma capture into the checkout")
    args = parser.parse_args()
    if args.command == "capture":
        data = render(json.loads(run("kscreen-doctor", "-j"))["outputs"])
        print(data)
        Path(layout_file).write_text(data)
    elif args.command == "rollback":
        rollback()
    else:
        path = invocation_dir / args.monitors if args.monitors else None
        if args.legacy and args.guided is not None:
            parser.error("--guided and --legacy cannot be combined")
        if args.legacy:
            with_layout(validate if args.command == "validate" else deploy, path)
        else:
            portable(args.command, path, args.preset, args.guided)
