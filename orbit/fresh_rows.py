"""Fresh Orbit v0.2.0. Reuse the alongside geometry code without profile state."""
import os
from pathlib import Path
import runpy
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
        binary = api['build'](Path(tmp), source)
        os.link(binary, destination)


def plan(api, env, config, data):
    shader = env.get('ORBIT_WALLPAPER_SHADER')
    if (shader not in api['ROW_SHADERS'] or
            env.get('ORBIT_WALLPAPER_SCALE_BETWEEN_MONITORS') != '1'):
        return None
    g = api['geometry']()
    if len(g) < 2 or set(g) != set(api['outputs']()):
        return None
    if shader == 'wave.frag':
        wave = (config / name / 'shaders/wave.frag').read_bytes()
        if wave != (data / name / 'wave.frag').read_bytes():
            return None
    return api['layout_env'](g, shader)


def launch():
    try:
        job = plan(shared(), os.environ, home / '.config', home / '.local/share')
        if job:
            binary = lib / name
            os.execve(binary, [str(binary)], dict(os.environ, **job))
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
