"""Read-only Umbra checks. Run with bash install.sh --doctor [ID]."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import tomllib


def query(*args):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=5,
                                stdin=subprocess.DEVNULL, env=dict(os.environ, LC_ALL='C'))
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def renderer_advice(probe):
    invocation = probe('/usr/bin/systemctl', '--user', 'show', '-p', 'InvocationID',
                       '--value', 'umbriel.service')
    if not invocation or not re.fullmatch('[a-f0-9]{32}', invocation):
        return
    logs = probe('/usr/bin/journalctl', '--user', '-b', '--no-pager', '-o', 'cat',
                 '-n', '500', '_SYSTEMD_INVOCATION_ID='+invocation) or ''
    if 'Software rendering detected' in logs and 'Failed to initialize EGL' in logs:
        print('WARN Umbriel rejected software rendering. Check VM graphics. For QXL try VirtIO-GPU.')
    elif re.search(r'GL renderer:.*(llvmpipe|softpipe|swrast)', logs, re.I):
        print('INFO Software rendering detected. Consider static wallpaper to reduce CPU usage.')


def registration_ok(location, executable, mode_check):
    try:
        return (not location.is_symlink() and location.is_file() and location.stat().st_uid == 0
                and mode_check(location, executable))
    except OSError:
        return False


def valid_manifest(base, profile, revision):
    marker = base/'manifest.json'
    if (base.resolve() != base or base.stat().st_uid != os.getuid() or
            marker.is_symlink() or not marker.is_file() or marker.stat().st_uid != os.getuid()):
        return False
    data = json.loads(marker.read_text())
    files = data['files']
    if data['slot'] != profile or data['rev'] != revision or not isinstance(files, dict):
        return False
    for name, value in files.items():
        path = Path(name)
        if (not name or path.is_absolute() or '..' in path.parts or str(path) != name or
                not isinstance(value, str) or not re.fullmatch('[a-f0-9]{64}', value)):
            return False
    required = ('config/umbriel/config.toml', 'config/noctalia/config.toml', 'session_graph.py')
    return all(name in files and (base/name).resolve() == base/name and (base/name).is_file()
               for name in required)


def diagnose(home, profile, probe=query):
    errors = 0
    unknown = []

    def check(ok, label, advice):
        nonlocal errors
        errors += int(not ok)
        print('OK   ' + label if ok else 'FAIL ' + label + ' — ' + advice)

    cfg = Path(os.getenv('XDG_CONFIG_HOME') or home/'.config')
    if profile:
        if not re.fullmatch(r'umbra(?:-[2-9]|-[1-9][0-9]+)?', profile):
            print('Expected a session ID such as umbra or umbra-2.')
            return 2
        base = home/'.local/share'/(profile+'-session')
        cfg = base/'config'
        try:
            session = runpy.run_path(str(Path(__file__).with_name('session.py')))
            valid = valid_manifest(base, profile, session['REV'])
        except (OSError, ValueError, KeyError, TypeError, RuntimeError):
            valid = False
        check(valid, 'Session manifest', 'Check the session ID and profile directory.')
        if not valid:
            return 1
        for location, executable in [(Path('/usr/local/bin')/base.name, True),
                                     (Path('/usr/share/wayland-sessions')/(profile+'.desktop'), False)]:
            ok = registration_ok(location, executable, session['registration_mode'])
            check(ok, str(location), 'Check registration, owner and file permissions.')
    else:
        user = cfg/'systemd/user'
        links = [home/'.local/libexec/umbra/greeter.py', cfg/'noctalia/97-umbra-orbit-power.toml']
        links.extend((home/'.local/libexec/umbra-orbit').glob('*.py'))
        links.extend(user.glob('umbra-orbit*'))
        links.extend((user/'orbit-wallpaper-engine.service.d').glob('*umbra*.conf'))
        for link in links:
            if link.is_symlink() and not link.exists():
                check(False, str(link), 'Broken link. Check the original Umbra checkout.')
        snapshots = home/'.local/state/umbra-orbit'
        try:
            sizes = [f.stat().st_size for f in snapshots.glob('orbit-*.png')
                     if not f.is_symlink() and f.is_file()]
            if sizes:
                print(f'INFO Orbit snapshots: {len(sizes)}, {sum(sizes)/1048576:.1f} MiB')
        except OSError:
            print('WARN Cannot inspect Orbit snapshots')
    print('Profile', profile or 'standard XDG directories')
    for package in ('umbriel', 'noctalia', 'luciole', 'xdg-desktop-portal-umbriel'):
        version = probe('/usr/bin/pacman', '-Q', package)
        print('INFO', version or package + ' package unavailable or installed under another name')
    for name in ('umbriel', 'noctalia'):
        path = cfg/name
        args = ['-c', path/'config.toml'] if name == 'umbriel' else [path]
        exists = (path/'config.toml').is_file() if name == 'umbriel' else path.is_dir()
        check(exists and probe('/usr/bin/'+name, 'config', 'validate', *args) is not None,
              name + ' configuration', 'Check the installation and run ' +
              name + ' config validate ' + ('-c ' if name == 'umbriel' else '') + str(args[-1]))
    layout = cfg/'umbriel/outputs.toml'
    if layout.is_file():
        try:
            outputs = tomllib.loads(layout.read_text()).get('output', {})
            check(isinstance(outputs, dict), 'Output table', 'Review outputs.toml.')
        except (OSError, ValueError):
            check(False, 'Output configuration', 'Review outputs.toml syntax.')
    units = ['umbriel.service', 'xdg-desktop-portal.service']
    renderer_advice(probe)
    if profile:
        if (base/'orbit/session_orbit.py').is_file():
            units.append(base.name+'-orbit.service')
            print('INFO Private Orbit installed. Inactive can mean static mode or another session.')
        else:
            print('INFO Static profile. Private Orbit not installed.')
    else:
        units += ['umbra-orbit-login.service', 'umbra-orbit-sync.service',
                  'umbra-orbit-sync.path', 'orbit-wallpaper-engine.service']
    for unit in units + ['display-manager.service']:
        scope = [] if unit == 'display-manager.service' else ['--user']
        status = probe('/usr/bin/systemctl', *scope, 'show', '-p', 'ActiveState', '--value', unit)
        if not status and unit in ('umbriel.service', 'xdg-desktop-portal.service', 'display-manager.service'):
            unknown.append(unit)
        if status == 'failed':
            check(False, unit, 'Inspect systemctl ' + ('--user ' if scope else '') + 'status ' + unit)
        else:
            print('INFO', unit, status or 'unavailable')
    if not profile and (home/'.local/state/umbra-orbit/greeter-request').is_file():
        print('INFO Greeter sync pending. Check again after first login.')
    print('Failures:', errors)
    if unknown:
        print('WARN Runtime unverified:', ', '.join(unknown))
    return 1 if errors else 3 if unknown else 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile', nargs='?')
    raise SystemExit(diagnose(Path.home(), parser.parse_args().profile))
