import os, sys, json, shutil, tempfile, subprocess as sp, tomllib, re
from pathlib import Path
root = Path(__file__).resolve().parent
os.chdir(root)
cfg = Path(os.getenv("XDG_CONFIG_HOME") or Path.home()/".config")
state = Path(os.getenv("XDG_STATE_HOME") or Path.home()/".local/state")/"umbra-backups"
files = ["umbriel/outputs.toml","noctalia/90-launcher.toml","umbriel/personal.py","umbriel/bindings.toml","umbriel/config.toml"]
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
def validate():
    for f in files:
        if f.endswith(".toml"): tomllib.loads(Path(f).read_text())
        else: compile(Path(f).read_text(), f, "exec")
    require('output' in tomllib.loads(Path(files[0]).read_text()),'Capture monitors in Plasma first')
    print(run('umbriel','config','validate',env=dict(os.environ,XDG_CONFIG_HOME=str(root))))
def deploy():
    require(os.getuid()!=0,'Run as your desktop user')
    require(not run('git','status','--porcelain').strip(),'Commit changes first')
    for f in files: run('git','ls-files','--error-unmatch',f)
    require('sv_se.utf8' in run('locale','-a').lower().splitlines(),'Generate sv_SE.UTF-8 first')
    validate()
    state.mkdir(parents=True,exist_ok=True)
    backup=Path(tempfile.mkdtemp(dir=state))
    for f in files:
        dest=cfg/f
        require(not dest.is_symlink() and not dest.parent.is_symlink(),f'Review symlink {dest}')
        if dest.exists(): copy(dest,backup/f)
    (backup/'commit').write_text(run('git','rev-parse','HEAD'))
    (state/'latest').write_text(backup.name)
    print('Backup',backup)
    for f in files: copy(Path(f),cfg/f)
    print(run('umbriel','config','validate'))
def rollback():
    backup=state/(state/'latest').read_text().strip()
    require((backup/'commit').is_file(),'No backup')
    for f in files:
        if (backup/f).exists(): copy(backup/f,cfg/f)
        else: (cfg/f).unlink(missing_ok=True)
    print('Restored',backup)
if __name__=='__main__':
    cmd=sys.argv[1:]
    if cmd==['capture']:
        data=render(json.loads(run('kscreen-doctor','-j'))['outputs'])
        print(data)
        Path(files[0]).write_text(data)
    elif cmd==['validate']: validate()
    elif cmd==['deploy']: deploy()
    elif cmd==['rollback']: rollback()
    else: sys.exit('Use capture | validate | deploy | rollback')
