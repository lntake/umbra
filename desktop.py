import argparse
import os, sys, json, shutil, tempfile, subprocess as sp, tomllib, re
from pathlib import Path
root = Path(__file__).resolve().parent
invocation_dir = Path.cwd()
os.chdir(root)
cfg = Path(os.getenv("XDG_CONFIG_HOME") or Path.home()/".config")
state = Path(os.getenv("XDG_STATE_HOME") or Path.home()/".local/state")/"umbra-backups"
base_files = ["umbriel/outputs.toml", "umbriel/personal.py", "umbriel/bindings.toml", "umbriel/config.toml"]
fragments = sorted(x.relative_to(root).as_posix() for x in (root/"noctalia").glob("*.toml"))
files = [base_files[0], *fragments, *base_files[1:]]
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
        t.write(src.read_bytes())
    os.replace(t.name,dst)
def validate(source=None):
    source = source or root
    for f in files:
        if f.endswith(".toml"): tomllib.loads((source/f).read_text())
        else: compile((source/f).read_text(), f, "exec")
    layout = tomllib.loads((source/base_files[0]).read_text())
    outputs = layout.get("output")
    require(isinstance(outputs, dict) and outputs and all(isinstance(v, dict) for v in outputs.values()),
            "Expected an [output] table with at least one connector")
    general = layout.get("general", {})
    require(isinstance(general, dict) and
            ("xwayland_primary_output" not in general or general["xwayland_primary_output"] in outputs),
            "Primary output must reference a configured connector")
    print(run('umbriel','config','validate',env=dict(os.environ,XDG_CONFIG_HOME=str(source))))

def with_layout(action, path):
    if path is None:
        return action()
    require(path.is_file() and not path.is_symlink(), "Expected a regular monitor profile")
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory)
        for f in files:
            require((root/f).is_file() and not (root/f).is_symlink() and not (root/f).parent.is_symlink(), f"Review source {f}")
            copy(path if f == base_files[0] else root/f, source/f)
        return action(source)

def safe_destination(f):
    path = Path(f)
    require(f in base_files or (path.parent == Path("noctalia") and path.suffix == ".toml"
            and str(path) == f), f"Invalid backup path {f}")
    dest = cfg/path
    require(not dest.parent.is_symlink(), f"Review directory {dest.parent}")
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
    managed = {}
    for f in files:
        dest = safe_destination(f)
        if dest.is_symlink():
            require(f in fragments and dest.resolve() == root/f, f"Review symlink {dest}")
            print("Keeping existing link", dest)
            continue
        require(dest.resolve() != root/f, "Configuration points at checkout")
        managed[f] = dest.exists()
    state.mkdir(parents=True,exist_ok=True)
    backup = Path(tempfile.mkdtemp(dir=state))
    for f, exists in managed.items():
        if exists:
            copy(cfg/f, backup/f)
    (backup/"manifest.json").write_text(json.dumps(managed, indent=2))
    (backup/"commit").write_text(run("git","rev-parse","HEAD"))
    pointer = backup/"pointer"
    pointer.write_text(backup.name)
    os.replace(pointer, state/"latest")
    print("Backup", backup)
    for f in managed:
        copy((source or root)/f, cfg/f)
    print(run("umbriel","config","validate"))

def rollback():
    name = (state/"latest").read_text().strip()
    require(re.fullmatch(r"tmp[a-zA-Z0-9_-]+", name), "Invalid backup name")
    backup = state/name
    require(not backup.is_symlink() and (backup/"commit").is_file(), "No backup")
    manifest = backup/"manifest.json"
    if manifest.is_file():
        managed = json.loads(manifest.read_text())
        require(isinstance(managed, dict) and managed, "Invalid manifest")
    else:
        # Legacy backups cannot distinguish absent files from unmanaged ones.
        print("Legacy backup. Restoring saved files only.")
        managed = {f: True for f in [*base_files, "noctalia/90-launcher.toml"]
                   if (backup/f).is_file()}
    for f, exists in managed.items():
        dest = safe_destination(f)
        require(not dest.is_symlink() and dest.resolve() != root/f, f"Review {dest}")
        saved = backup/f
        require(type(exists) is bool and not saved.is_symlink()
                and not saved.parent.is_symlink() and saved.is_file() == exists,
                f"Invalid backup entry {f}")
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
        commands.add_parser(name).add_argument("--monitors", type=Path, help="external monitor TOML")
    commands.add_parser("rollback")
    commands.add_parser("capture", help="legacy Plasma capture into the checkout")
    args = parser.parse_args()
    if args.command == "capture":
        data = render(json.loads(run("kscreen-doctor", "-j"))["outputs"])
        print(data)
        Path(files[0]).write_text(data)
    elif args.command == "rollback":
        rollback()
    else:
        path = invocation_dir / args.monitors if args.monitors else None
        with_layout(validate if args.command == "validate" else deploy, path)
