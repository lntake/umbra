"""Fresh Orbit v0.2.0. Reuse the alongside geometry code without profile state."""
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

base = Path(__file__).resolve().parent
home = Path.home()
name = 'orbit-wallpaper-engine'
lib = home / '.local/libexec/umbra-orbit'
stock = home / '.local/bin' / name


def shared():
    return runpy.run_path(str(base / 'session_orbit.py'))


def build(source, destination):
    # The fresh installer already fetched the pinned tree. Do not fetch it again.
    api = shared()
    rev = subprocess.check_output(['git', '--no-replace-objects', '-C', source,
                                   'rev-parse', 'HEAD'], text=True).strip()
    if rev != api['REV']:
        raise RuntimeError('Unexpected Orbit revision')
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        folder = Path(tmp)
        for f in source.iterdir():
            if f.name == 'Makefile' or f.suffix in ('.c', '.h'):
                shutil.copyfile(f, folder / f.name)
        renderer = folder / 'renderer.c'
        renderer.write_text(api['patch'](renderer.read_text()))
        subprocess.run(['make', name], cwd=folder, check=True, timeout=120)
        os.link(folder / name, destination)


def plan(api, env, config, data):
    if (env.get('ORBIT_WALLPAPER_SHADER') != 'wave.frag' or
            env.get('ORBIT_WALLPAPER_SCALE_BETWEEN_MONITORS') != '1'):
        return None
    g = api['geometry']()
    if len(g) < 2 or set(g) != set(api['outputs']()):
        return None
    wave = (config / name / 'shaders/wave.frag').read_text()
    if wave != (data / name / 'wave.frag').read_text():
        return None
    return api['row_shader'](wave, g), api['layout_env'](g)


def launch():
    try:
        job = plan(shared(), os.environ, home / '.config', home / '.local/share')
        if job:
            text, env = job
            directory = Path(os.environ['XDG_RUNTIME_DIR']) / 'umbra-wave-rows'
            directory.mkdir(mode=0o700, exist_ok=True)
            if directory.is_symlink() or directory.stat().st_uid != os.getuid():
                raise RuntimeError('Unexpected runtime directory')
            shader = directory / 'wave.frag'
            with tempfile.NamedTemporaryFile('w', dir=directory, delete=False) as out:
                out.write(text)
            os.replace(out.name, shader)
            binary = lib / name
            os.execve(binary, [str(binary), str(shader)], dict(os.environ, **env))
    except Exception as exc:
        print('Using stock Orbit:', exc, file=sys.stderr, flush=True)
    os.execv(stock, [str(stock)])


if __name__ == '__main__':
    if sys.argv[1:] == ['launch']:
        launch()
    elif len(sys.argv) == 3 and sys.argv[1] == 'build':
        build(Path(sys.argv[2]), lib / name)
    else:
        sys.exit('Expected build SOURCE or launch')
