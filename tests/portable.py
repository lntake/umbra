"""Run as an ordinary user. No desktop session required."""
import os, shutil, subprocess as sp, sys, tempfile
from pathlib import Path

source = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    home = Path(tmp)
    repo, cfg, state = home/"repo", home/"cfg", home/"state"
    repo.mkdir()
    env = dict(HOME=tmp, PATH=os.environ["PATH"], XDG_CONFIG_HOME=str(cfg),
               XDG_STATE_HOME=str(state), GIT_CONFIG_NOSYSTEM="1")
    def run(*cmd, fail=False):
        result = sp.run(cmd, cwd=repo, env=env, capture_output=True, text=True)
        if bool(result.returncode) != fail:
            raise RuntimeError(result.stdout + result.stderr)
        return result.stdout + result.stderr
    def desktop(action, **kw):
        return run(sys.executable, "-c", """
import desktop as d, sys
real = d.run
def simulate(*args, **kw):
    if args[0] == "locale": return "sv_SE.utf8"
    if args[0] == "umbriel": return "simulated"
    return real(*args, **kw)
d.run = simulate
getattr(d,sys.argv[1])()
""", action, **kw)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    shutil.copy(source/"desktop.py", repo)
    for directory in ("umbriel","noctalia"):
        (repo/directory).mkdir()
    for name in ("config.toml","bindings.toml","personal.py","outputs.toml"):
        (repo/"umbriel"/name).write_text("[output.TEST]" if name=="outputs.toml" else "")
    for path in (source/"noctalia").glob("*.toml"):
        shutil.copy(path,repo/"noctalia")
    extra = repo/"noctalia/96-test.toml"
    extra.write_text("test = true")
    run("git","init")
    def commit():
        run("git","add",".")
        run("git","-c","user.name=Test","-c","user.email=test@example.invalid","commit","-m","fixture")
    commit()
    desktop("deploy")
    n = cfg/"noctalia"
    for path in (repo/"noctalia").glob("*.toml"):
        assert (n/path.name).read_bytes() == path.read_bytes()
    desktop("rollback")
    assert not list(n.iterdir())
    dock, icons, launcher = (n/f for f in ("92-dock.toml","93-icons.toml","90-launcher.toml"))
    launcher.write_text("original")
    dock.symlink_to(repo/"noctalia"/dock.name)
    icons.symlink_to(dock)
    orbit = n/"95-umbra.toml"
    orbit.symlink_to(home/"orbit")
    assert "Review symlink" in desktop("deploy",fail=True)
    assert launcher.read_text()=="original"
    icons.unlink()
    icons.symlink_to(repo/"noctalia"/icons.name)
    desktop("deploy")
    later = n/"97-later.toml"
    later.write_text("keep")
    (repo/"noctalia"/later.name).write_text("later=true")
    extra.unlink()
    commit()
    desktop("rollback")
    assert later.read_text()=="keep" and not (n/extra.name).exists()
    assert launcher.read_text()=="original"
    assert all(x.is_symlink() for x in (dock, icons, orbit))
    backups = state/"umbra-backups"
    backup = backups/(backups/"latest").read_text()
    (backup/"manifest.json").unlink()
    launcher.write_text("replacement")
    assert "Missing backup manifest" in desktop("rollback",fail=True)
    (backup/"deployed.json").unlink()
    assert "Missing backup manifest" in desktop("rollback",fail=True)
    (backup/"originals.json").unlink()
    backup = backup.rename(backups/"tmplegacy")
    (backups/"latest").write_text(backup.name)
    assert "Preserve later edit" in desktop("rollback",fail=True)
    assert launcher.read_text()=="replacement"
    launcher.rename(home/"saved")
    desktop("rollback")
    assert launcher.read_text()=="original" and later.read_text()=="keep"
    print("Portable deployment and recovery tests passed")
