"""Read-only Umbra checks. Run with bash install.sh --doctor [ID]."""
import argparse
import json
import os
from pathlib import Path
import re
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


def diagnose(home, profile, probe=query):
    errors = 0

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
        marker = base/'manifest.json'
        try:
            valid = (base.resolve() == base and not marker.is_symlink() and marker.is_file()
                     and json.loads(marker.read_text())['slot'] == profile)
        except (OSError, ValueError, KeyError, TypeError, RuntimeError):
            valid = False
        check(valid, 'Session manifest', 'Check the session ID and profile directory.')
        if not valid:
            return 1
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
        if status == 'failed':
            check(False, unit, 'Inspect systemctl ' + ('--user ' if scope else '') + 'status ' + unit)
        else:
            print('INFO', unit, status or 'unavailable')
    if not profile and (home/'.local/state/umbra-orbit/greeter-request').is_file():
        print('INFO Greeter sync pending. Check again after first login.')
    print('Failures:', errors)
    return int(bool(errors))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile', nargs='?')
    raise SystemExit(diagnose(Path.home(), parser.parse_args().profile))
